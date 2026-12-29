"""Synthetic saved-source profiles: tests authored before importer implementation."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest
import capture_to_evidence as c
import bond_doctor as doctor
import raw_to_capture as r
from test_capture import raw, context

ROOT = Path(__file__).resolve().parents[1]


def bundle(name='active'):
    capture = context(raw(name))
    provenance = capture.pop('provenance')
    binding = {k: capture[k] for k in ('socket_id', 'direction', 'start_s', 'end_s')}
    capture.pop('route')
    capture.pop('benchmark')
    benchmark = {'start': {'version': 'iperf 3.12', 'test_start': {
        'protocol': 'TCP', 'num_streams': 1, 'omit': 0,
        'reverse': int(binding['direction'] == 'reverse')}, 'connected': [{'socket': 5}]},
        'end': {'sum_received': {'start': 0, 'end': 10, 'seconds': 10,
                                'bytes': 15000000, 'sender': False},
                'streams': [{'receiver': {'socket': 5, 'start': 0, 'end': 10,
                            'seconds': 10, 'bytes': 15000000, 'sender': False}}]}}
    for item in (benchmark['end']['sum_received'], benchmark['end']['streams'][0]['receiver']):
        item['sender'] = binding['direction'] == 'forward'
    return {'version': 1, 'clock': 'operator-aligned monotonic seconds',
            'provenance': provenance, 'observations': capture,
            'route': dict(binding, profile='iproute2-6.1-route-get-json', version='iproute2-6.1.0',
                          command='ip -j route get 192.0.2.2', output=json.dumps([{'dst': '192.0.2.2', 'dev': capture['expected_route']}])),
            'benchmark': dict(binding, profile='iperf3-3.12-tcp-json', version='iperf 3.12',
                              command='saved iperf3 -J client output', output=json.dumps(benchmark))}


def mutate_output(data, part, change):
    value = json.loads(data[part]['output'])
    change(value)
    data[part]['output'] = json.dumps(value)


@pytest.mark.parametrize('name,classification', [('active', 'bond-observed'),
    ('idle', 'present-but-idle-or-backup'), ('reset', 'insufficient-evidence'),
    ('reverse', 'bond-observed')])
def test_pipeline(name, classification):
    result = r.translate(bundle(name))
    assert result['status'] == 'normalized', result
    normalized = result['capture']
    assert normalized['benchmark']['loaded_rtt_ms'] is None
    assert normalized['flows'] == raw(name)['flows']
    assert normalized['provenance']['raw_sources'][0]['source'] == 'route'
    evidence = c.translate(normalized)['evidence']
    assert doctor.analyze(evidence)['runs'][0]['classification'] == classification
    assert len(result['sources']['route']['sha256']) == 64


@pytest.mark.parametrize('part', ['route', 'benchmark'])
@pytest.mark.parametrize('field,value', [('socket_id', 'unrelated'), ('direction', 'reverse'), ('start_s', 99)])
def test_stale_and_association(part, field, value):
    data = bundle()
    data[part][field] = value
    assert r.translate(data)['status'] == 'incomplete'


def test_missing_observations_and_context():
    data = bundle()
    data['observations'] = None
    result = r.translate(data)
    assert result['status'] == 'incomplete' and result['capture'] is None
    data = bundle()
    data['observations'].pop('evidence_context')
    data['observations'].pop('context_binding')
    assert c.translate(r.translate(data)['capture'])['status'] == 'incomplete'


@pytest.mark.parametrize('change', [
    lambda d: d.update(version=2), lambda d: d.update(extra=True),
    lambda d: d['route'].update(profile='ss-generic'),
    lambda d: d['route'].update(version='unknown'),
    lambda d: d['benchmark'].update(version='iperf 3.99'),
    lambda d: d['observations']['socket'].update(negotiated=None),
    lambda d: d['route'].update(output='{}'),
    lambda d: d['route'].update(output='[]'),
    lambda d: d['route'].update(output='[{"dev":"a"},{"dev":"b"}]'),
    lambda d: d['route'].update(output='[{"dev":"a","multipath":[]}]'),
    lambda d: d['route'].update(output='[{"type":"blackhole","dev":"a"}]'),
    lambda d: d['route'].update(output='[{"dev":null}]'),
    lambda d: d['benchmark'].update(output='{}'),
    lambda d: d['benchmark'].update(output='{"error":"interrupted"}'),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start'].update(version='iperf 3.99')),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start']['test_start'].update(protocol='UDP')),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start']['test_start'].update(num_streams=2)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start']['test_start'].update(omit=1)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start']['test_start'].update(reverse=2)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start']['test_start'].update(bidirectional=1)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['end']['sum_received'].update(bytes=-1)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['end']['sum_received'].update(sender=1)), 
    lambda d: mutate_output(d, 'benchmark', lambda v: v['end']['sum_received'].update(seconds=True)),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['start'].update(connected=[])),
    lambda d: mutate_output(d, 'benchmark', lambda v: v['end'].update(streams=[])),
    lambda d: d['route'].update(output='x'),
    lambda d: d['route'].update(output='{"a":1,"a":2}'),
    lambda d: d['route'].update(output='{"a":NaN}'),
    lambda d: d['route'].update(output='{"a":1e999}'),
])
def test_rejected(change):
    data = bundle()
    change(data)
    with pytest.raises((ValueError, c.ValidationError)):
        r.translate(data)


@pytest.mark.parametrize('change', [
    lambda v: v['end']['sum_received'].update(end=9),
    lambda v: v['end']['sum_received'].update(start=1),
    lambda v: v['end']['sum_received'].update(seconds=9),
    lambda v: v['end']['streams'][0]['receiver'].update(bytes=1),
    lambda v: v['end']['streams'][0]['receiver'].update(socket=6),
    lambda v: v['start']['test_start'].update(reverse=1),
    lambda v: v['end']['sum_received'].update(sender=False),
])
def test_benchmark_ambiguous_window_direction(change):
    data = bundle()
    mutate_output(data, 'benchmark', change)
    assert r.translate(data)['status'] == 'incomplete'


@pytest.mark.parametrize('name', ['active', 'reverse'])
def test_pinned_client_role_flags(name):
    data = bundle(name)
    source = json.loads(data['benchmark']['output'])
    expected = name == 'active'
    assert source['end']['sum_received']['sender'] is expected
    assert source['end']['streams'][0]['receiver']['sender'] is expected
    for item in (source['end']['sum_received'], source['end']['streams'][0]['receiver']):
        item['sender'] = not expected
    data['benchmark']['output'] = json.dumps(source)
    result = r.translate(data)
    assert result['status'] == 'incomplete'
    assert result['reasons'] == ['benchmark: not a matching client-side summary']


@pytest.mark.parametrize('name,classification', [
    ('fallback', 'no-provable-bond'), ('backup', 'present-but-idle-or-backup')])
def test_non_active_pipeline(name, classification):
    evidence = c.translate(r.translate(bundle(name))['capture'])['evidence']
    assert doctor.analyze(evidence)['runs'][0]['classification'] == classification


def test_route_prediction_does_not_replace_observed_flow_device():
    data = bundle()
    data['observations']['flows'][0]['device'] = 'unintended'
    normalized = r.translate(data)['capture']
    assert normalized['route']['device'] == normalized['expected_route']
    assert normalized['flows'][0]['device'] == 'unintended'
    evidence = c.translate(normalized)['evidence']
    assert doctor.analyze(evidence)['runs'][0]['classification'] == 'wrong-egress'
    mutate_output(data, 'route', lambda v: v[0].update(dev='unintended-route'))
    assert r.translate(data)['capture']['route']['device'] == 'unintended-route'


def test_route_only_never_proves_bond_and_reports_legacy_semantics():
    data = bundle()
    data['observations']['flows'] = []
    result = r.translate(data)
    assert result['diagnostics']['route_basis'] == 'lookup-prediction-only'
    assert result['diagnostics']['egress_basis'] == 'independent-observations-only'
    assert result['diagnostics']['clock'] == data['clock']
    evidence = c.translate(result['capture'])['evidence']
    assert doctor.analyze(evidence)['runs'][0]['classification'] == 'no-provable-bond'


def test_unknown_counters_are_not_filled_from_receiver_total():
    normalized = r.translate(bundle('missing-counters'))['capture']
    assert normalized['flows'] == raw('missing-counters')['flows']
    result = c.translate(normalized)
    assert result['status'] == 'incomplete'
    assert 'missing counters' in ' '.join(result['reasons'])


def test_asymmetric_receiver_and_local_duration_is_incomplete():
    data = bundle()
    # iperf 3.12 stream receiver.seconds can be local end_time while its end
    # and sum_received.seconds use receiver_time. Never guess alignment.
    mutate_output(data, 'benchmark', lambda v:
                  v['end']['streams'][0]['receiver'].update(seconds=9.9))
    result = r.translate(data)
    assert result['status'] == 'incomplete'
    assert result['capture'] is None
    assert 'benchmark: ambiguous receiver summary' in result['reasons']


def test_public_bundle():
    data = r.decode((ROOT / 'raw-bundles/synthetic.json').read_text())
    result = r.translate(data)
    assert result['status'] == 'normalized'
    assert c.translate(result['capture'])['status'] == 'incomplete'


def test_invalid_window_zero_bytes_and_schema():
    data = bundle()
    data['observations']['end_s'] = 100
    assert r.translate(data)['status'] == 'incomplete'
    data = bundle()
    mutate_output(data, 'benchmark', lambda v: v['end']['sum_received'].update(bytes=0))
    mutate_output(data, 'benchmark', lambda v: v['end']['streams'][0]['receiver'].update(bytes=0))
    assert r.translate(data)['capture']['benchmark']['delivered_bytes'] == 0
    from jsonschema import Draft202012Validator
    Draft202012Validator.check_schema(r.schema())


def test_cli(tmp_path, capsys, monkeypatch):
    source = tmp_path / 'bundle.json'
    target = tmp_path / 'normalized.json'
    source.write_text(json.dumps(bundle()))
    proc = subprocess.run([sys.executable, str(ROOT / 'raw_to_capture.py'), str(source),
                           '--capture-out', str(target)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    evidence = tmp_path / 'evidence.json'
    proc = subprocess.run([sys.executable, str(ROOT / 'capture_to_evidence.py'), str(target),
                           '--evidence-out', str(evidence)], capture_output=True, text=True)
    assert proc.returncode == 0
    proc = subprocess.run([sys.executable, str(ROOT / 'bond_doctor.py'), str(evidence)], capture_output=True, text=True)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)['runs'][0]['classification'] == 'bond-observed'
    assert r.main([str(source)]) == 0
    before = source.read_bytes()
    assert r.main([str(source), '--capture-out', str(source)]) == 2
    assert source.read_bytes() == before
    assert r.main([str(source), '--capture-out', str(tmp_path / 'absent/out')]) == 2
    data = bundle()
    data['observations'] = None
    source.write_text(json.dumps(data))
    assert r.main([str(source), '--capture-out', str(target)]) == 1
    assert json.loads(target.read_text())['version'] == 1
    for payload in [b'x', b'\xff', b' ' * (c.MAX_BYTES + 1), b'{"x":NaN}']:
        source.write_bytes(payload)
        assert r.main([str(source)]) == 2
    assert r.main([str(tmp_path / 'missing')]) == 2
    monkeypatch.setattr(sys, 'argv', ['raw_to_capture.py', str(source)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / 'raw_to_capture.py'), run_name='__main__')
    assert exc.value.code == 2
    assert 'rejected' in capsys.readouterr().out
