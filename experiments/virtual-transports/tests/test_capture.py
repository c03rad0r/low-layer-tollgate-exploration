"""Offline capture contract and translation acceptance; written before adapter."""
import runpy
import json
from pathlib import Path
import subprocess
import sys

import pytest
import bond_doctor as doctor
import capture_to_evidence as c

ROOT = Path(__file__).resolve().parents[1]


def raw(name='active'):
    return json.loads((ROOT / 'captures' / (name + '.json')).read_text())


def context(data):
    evidence = json.loads((ROOT / 'fixtures/symmetric.json').read_text())
    evidence['runs'] = [evidence['runs'][3]]
    run = evidence['runs'][0]
    run.update(direction=data['direction'], monotonic_start_s=data['start_s'],
               duration_s=data['end_s'] - data['start_s'])
    run['quote']['direction'] = data['direction']
    data['evidence_context'] = evidence
    data['context_binding'] = dict(socket_id=data['socket_id'], evidence_sha256=c.context_digest(evidence))
    return data


def test_active_and_idle_are_distinct():
    for name, classification in [('active', 'bond-observed'), ('idle', 'present-but-idle-or-backup'),
                                  ('backup', 'present-but-idle-or-backup'), ('fallback', 'no-provable-bond'),
                                  ('wrong-route', 'wrong-egress'), ('reset', 'insufficient-evidence'),
                                  ('reverse', 'bond-observed'), ('format-variation', 'bond-observed')]:
        result = c.translate(context(raw(name)))
        assert result['status'] == 'complete', result
        doctor.validate(result['evidence'])
        report = doctor.analyze(result['evidence'])
        assert report['runs'][0]['classification'] == classification
        assert report['groups'][0]['combined_claim'] is False


@pytest.mark.parametrize('name,reason', [('unassociated', 'association'), ('stale', 'window'),
                                         ('missing-counters', 'counters'), ('duplicate', 'ambiguous')])
def test_incomplete_mapping(name, reason):
    result = c.translate(context(raw(name)))
    assert result['status'] == 'incomplete'
    assert reason in ' '.join(result['reasons'])
    assert result['evidence'] is None


def test_no_context_never_invents_ledger():
    result = c.translate(raw())
    assert result['status'] == 'incomplete'
    assert result['evidence'] is None
    assert 'v1 context' in ' '.join(result['reasons'])


@pytest.mark.parametrize('change', [lambda d: d.update(version=2), lambda d: d.update(extra=True),
    lambda d: d['flows'][0].update(start_bytes=-1), lambda d: d['socket'].update(negotiated='yes')])
def test_bad_contract(change):
    data = raw()
    change(data)
    with pytest.raises(c.ValidationError):
        c.translate(data)


@pytest.mark.parametrize('part', ['socket', 'route', 'benchmark', 'flows'])
@pytest.mark.parametrize('field,value', [('socket_id', 'other'), ('direction', 'reverse'), ('start_s', 999)])
def test_matching(part, field, value):
    data = context(raw())
    item = data[part]
    if part == 'flows':
        item = item[0]
        if field == 'socket_id':
            field = 'parent_socket'
    item[field] = value
    assert c.translate(data)['status'] == 'incomplete'


def test_context_rejected_and_incompatible():
    data = context(raw())
    data['evidence_context']['version'] = 2
    with pytest.raises(c.ValidationError):
        c.translate(data)
    for field, value in [('direction', 'reverse'), ('monotonic_start_s', 555), ('duration_s', 333)]:
        data = context(raw())
        data['evidence_context']['runs'][0][field] = value
        assert c.translate(data)['status'] == 'incomplete'
    data = context(raw())
    data['evidence_context']['runs'] *= 2
    assert c.translate(data)['status'] == 'incomplete'


@pytest.mark.parametrize('field', ['delivered_bytes', 'loaded_rtt_ms'])
def test_missing_benchmark(field):
    data = context(raw())
    data['benchmark'][field] = None
    result = c.translate(data)
    if field == 'delivered_bytes':
        assert result['status'] == 'incomplete'
    else:
        assert result['evidence']['runs'][0]['loaded_rtt']['value'] is None


def test_context_identity_binding():
    for field in ('target', 'endpoint', 'tunnel', 'workload'):
        data = context(raw())
        data['evidence_context']['runs'][0][field] = 'unrelated'
        assert c.translate(data)['status'] == 'incomplete'
    data = context(raw())
    data.pop('context_binding')
    assert c.translate(data)['status'] == 'incomplete'
    data = context(raw())
    data['context_binding']['socket_id'] = 'unrelated'
    assert c.translate(data)['status'] == 'incomplete'


def test_finite_window_overflow():
    data = raw()
    data.update(start_s=0, end_s=5e-324)
    for part in [data['socket'], data['route'], data['benchmark'], *data['flows']]:
        part.update(start_s=0, end_s=5e-324)
    with pytest.raises(ValueError, match='non-finite'):
        c.translate(context(data))


def test_same_device_not_two_legs():
    data = context(raw())
    data['flows'][1]['expected_device'] = data['flows'][0]['expected_device']
    assert c.translate(data)['status'] == 'incomplete'


def test_contract_fixtures_and_unsupported():
    from jsonschema import Draft202012Validator
    schema = json.loads(c.SCHEMA.read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for path in (ROOT / 'captures').glob('*.json'):
        if path.name != 'malformed.json':
            validator.validate(json.loads(path.read_text()))
    assert raw('format-variation') == raw()
    for mutate in [lambda d: d['provenance'].update(parser_profile='ss-new-unknown'),
                   lambda d: d.pop('version'), lambda d: d['route'].update(device=None),
                   lambda d: d['flows'][0].update(state='CLOSED')]:
        data = raw()
        mutate(data)
        with pytest.raises(c.ValidationError):
            c.translate(data)


def test_no_flows_wrong_device_and_decrease():
    data = context(raw())
    data['flows'] = []
    assert c.translate(data)['evidence']['runs'][0]['socket']['subflows'] == []
    data = context(raw())
    data['flows'][0]['device'] = 'wrong'
    assert doctor.analyze(c.translate(data)['evidence'])['runs'][0]['classification'] == 'wrong-egress'
    data['flows'][0].update(start_bytes=99999, end_bytes=1, reset=False)
    assert doctor.analyze(c.translate(data)['evidence'])['runs'][0]['classification'] == 'insufficient-evidence'


def test_cli_replay(tmp_path):
    source = tmp_path / 'raw.json'
    source.write_text(json.dumps(context(raw())))
    target = tmp_path / 'evidence.json'
    proc = subprocess.run([sys.executable, str(ROOT / 'capture_to_evidence.py'), str(source),
                           '--evidence-out', str(target)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert len(result['raw_sha256']) == 64
    assert json.loads(target.read_text())['raw_artifact'] == context(raw())['evidence_context']['raw_artifact']
    proc = subprocess.run([sys.executable, str(ROOT / 'bond_doctor.py'), str(target)], capture_output=True, text=True)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)['runs'][0]['classification'] == 'bond-observed'


def test_invalid_window_and_nonfinite():
    data = context(raw())
    data['end_s'] = data['start_s']
    assert c.translate(data)['status'] == 'incomplete'
    for value in (float('nan'), float('inf'), -float('inf')):
        data = raw()
        data['start_s'] = value
        with pytest.raises(ValueError, match='non-finite'):
            c.translate(data)
    c.finite_tree([[], {}, 1.5, None, 'text'])


def test_entrypoint(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['capture_to_evidence.py', str(ROOT / 'captures/active.json')])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / 'capture_to_evidence.py'), run_name='__main__')
    assert exc.value.code == 1
    assert 'incomplete' in capsys.readouterr().out


def test_main_errors_and_incomplete(tmp_path, capsys):
    assert c.main([str(ROOT / 'captures/malformed.json')]) == 2
    assert c.main([str(tmp_path / 'absent')]) == 2
    path = tmp_path / 'huge'
    path.write_text(' ' * (c.MAX_BYTES + 1))
    assert c.main([str(path)]) == 2
    path.write_bytes(b'\xff')
    assert c.main([str(path)]) == 2
    path.write_text('{"version":1,"version":1}')
    assert c.main([str(path)]) == 2
    path.write_text('{"a":NaN}')
    assert c.main([str(path)]) == 2
    path.write_text(json.dumps(context(raw())))
    assert c.main([str(path)]) == 0
    before = path.read_bytes()
    assert c.main([str(path), '--evidence-out', str(path)]) == 2
    assert path.read_bytes() == before
    assert c.main([str(path), '--evidence-out', str(tmp_path / 'absent-dir/out')]) == 2
    target = tmp_path / 'out'
    path.write_text(json.dumps(raw()))
    assert c.main([str(path), '--evidence-out', str(target)]) == 1
    assert not target.exists()
    assert 'incomplete' in capsys.readouterr().out
