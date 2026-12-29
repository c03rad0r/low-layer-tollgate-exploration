"""S1 contract, unit and file-only CLI tests (authored before implementation)."""
import copy
import json
from pathlib import Path
import runpy
import sys

import pytest
from jsonschema import ValidationError

import datagram_replay as dr

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return json.loads((ROOT / 'datagram-fixtures/stall.json').read_text())


def test_matched_stall_and_exact_deadline():
    data = fixture()
    out = dr.analyze(data)
    baseline, stream = out['runs']
    assert baseline['verdict'] == 'PASS_SYNTHETIC'
    assert baseline['counts'] == dict(on_time=7, late=0, not_observed_by_deadline=0, unknown=0)
    assert stream['verdict'] == 'REJECT'
    assert stream['counts'] == dict(on_time=5, late=2, not_observed_by_deadline=0, unknown=0)
    assert stream['longest_observed_delivery_gap_ms'] == 300
    assert stream['recoveries'] == [dict(first_missed_deadline_ms=150, recovered_send_ms=300,
                                       confirmed_ms=420, interruption_ms=270)]
    assert stream['queue_peak_bytes'] is None
    assert data == fixture()
    data['runs'][0]['arrivals'][0]['at_ms'] = 50
    assert dr.analyze(data)['runs'][0]['outcomes'][0]['state'] == 'on_time'


def test_duplicates_reorder_and_missing_are_not_loss():
    data = fixture()
    run = data['runs'][0]
    run['arrivals'] = [dict(seq=1, at_ms=120), dict(seq=0, at_ms=130),
                       dict(seq=1, at_ms=140), dict(seq=2, at_ms=250)]
    out = dr.analyze(data)['runs'][0]
    assert out['duplicates'] == 1
    assert out['reordered'] == 1
    assert out['counts'] == dict(on_time=2, late=1, not_observed_by_deadline=4, unknown=0)
    assert out['verdict'] == 'REJECT'
    assert 'loss' not in out


def test_truncated_gapped_and_empty_observation():
    for intervals in ([[0, 125]], [[0, 125], [300, 650]], []):
        data = fixture()
        run = data['runs'][0]
        run['observed_ms'] = intervals
        run['queue_samples'] = []
        run['arrivals'] = [a for a in run['arrivals'] if any(s <= a['at_ms'] <= e for s, e in intervals)]
        out = dr.analyze(data)['runs'][0]
        assert out['counts']['unknown'] > 0
        assert out['verdict'] == 'INSUFFICIENT'
    data['runs'][0]['arrivals'] = []
    out = dr.analyze(data)['runs'][0]
    assert out['longest_observed_delivery_gap_ms'] is None
    data = fixture()
    data['runs'][0]['arrivals'] = []
    out = dr.analyze(data)['runs'][0]
    assert out['longest_observed_delivery_gap_ms'] == 650
    assert out['counts']['not_observed_by_deadline'] == 7


def test_queue_only_independent_samples_and_reject_precedes_unknown():
    data = fixture()
    run = data['runs'][0]
    run['queue_samples'] = [dict(at_ms=20, bytes=101)]
    run['observed_ms'] = [[0, 100]]
    run['arrivals'] = run['arrivals'][:1]
    out = dr.analyze(data)['runs'][0]
    assert out['queue_peak_bytes'] == 101
    assert out['verdict'] == 'REJECT'
    data['runs'][0]['queue_samples'][0]['bytes'] = 100
    assert dr.analyze(data)['runs'][0]['verdict'] == 'INSUFFICIENT'


def test_no_recovery_unknown_resets_and_sparse_load():
    data = fixture()
    run = data['runs'][1]
    run['arrivals'] = run['arrivals'][:4]
    out = dr.analyze(data)['runs'][1]
    assert out['recoveries'] == []
    assert out['unrecovered_first_miss_ms'] == 150
    data = fixture()
    data['ceilings']['max_send_gap_ms'] = 50
    out = dr.analyze(data)['runs'][1]
    assert out['recoveries'] == []
    data = fixture()
    run = data['runs'][1]
    run['observed_ms'] = [[0, 325], [450, 650]]
    run['arrivals'] = [a for a in run['arrivals'] if a['at_ms'] <= 325 or a['at_ms'] >= 450]
    assert dr.analyze(data)['runs'][1]['recoveries'] == []


def test_recovery_and_gap_ceilings_and_queue_requirement():
    data = fixture()
    data['ceilings'].update(max_late=10, max_gap_ms=1000, max_recovery_ms=1000)
    out = dr.analyze(data)['runs'][1]
    assert out['verdict'] == 'INSUFFICIENT'  # buffer evidence missing
    for run in data['runs']:
        run['queue_samples'] = [dict(at_ms=0, bytes=0)]
    assert dr.analyze(data)['runs'][1]['verdict'] == 'PASS_SYNTHETIC'
    data['ceilings']['max_recovery_ms'] = 269
    assert dr.analyze(data)['runs'][1]['verdict'] == 'REJECT'
    data['ceilings']['max_recovery_ms'] = 1000
    data['ceilings']['max_gap_ms'] = 299
    assert dr.analyze(data)['runs'][1]['verdict'] == 'REJECT'


@pytest.mark.parametrize('change', [
    lambda d: d.update(schema_version='bad'),
    lambda d: d.update(extra=True),
    lambda d: d.update(deadline_ms=float('nan')),
    lambda d: d['sends'].append(d['sends'][0]),
    lambda d: d['sends'][1].update(at_ms=0),
    lambda d: d['runs'][0].update(mode='ordered-stream'),
    lambda d: d['runs'][0].update(observed_ms=[[10, 0]]),
    lambda d: d['runs'][0].update(observed_ms=[[0, 50], [50, 650]]),
    lambda d: d['runs'][0]['arrivals'][0].update(seq=99),
    lambda d: d['runs'][0]['arrivals'][0].update(at_ms=700),
    lambda d: d['runs'][0]['arrivals'][1].update(at_ms=10),
    lambda d: d['sends'][0].update(bytes=65508),
    lambda d: d['runs'][0].update(queue_samples=[dict(at_ms=700, bytes=0)]),
    lambda d: d['runs'][0].update(queue_samples=[dict(at_ms=20, bytes=0), dict(at_ms=10, bytes=0)]),
    lambda d: d.update(sends=d['sends'] * 1500),
])
def test_invalid_contract(change):
    data = fixture()
    change(data)
    with pytest.raises(ValidationError):
        dr.analyze(data)


def test_observation_outside_load_does_not_create_gap():
    data = fixture()
    run = data['runs'][0]
    run.update(observed_ms=[[1000, 1100]], arrivals=[], queue_samples=[])
    assert dr.analyze(data)['runs'][0]['longest_observed_delivery_gap_ms'] is None


def test_reordered_recovery_waits_for_all_deliveries():
    data = fixture()
    data['sends'] = data['sends'][:3]
    data['deadline_ms'] = 200
    data['ceilings'].update(max_late=10, max_gap_ms=1000, max_recovery_ms=50)
    for run in data['runs']:
        run['arrivals'] = [dict(seq=2, at_ms=210), dict(seq=1, at_ms=290)]
    out = dr.analyze(data)['runs'][0]
    assert out['recoveries'][0]['confirmed_ms'] == 290
    assert out['recoveries'][0]['interruption_ms'] == 90
    assert out['verdict'] == 'REJECT'


def test_between_send_observation_hole_censors_recovery():
    data = fixture()
    data['sends'] = [dict(seq=i, at_ms=t, bytes=100) for i, t in enumerate([0, 300, 400])]
    data['ceilings'].update(max_late=10, max_gap_ms=1000, max_recovery_ms=1000)
    for run in data['runs']:
        run.update(observed_ms=[[0, 50], [300, 450]],
                   arrivals=[dict(seq=1, at_ms=310), dict(seq=2, at_ms=410)],
                   queue_samples=[dict(at_ms=0, bytes=0)])
    out = dr.analyze(data)['runs'][0]
    assert out['recoveries'] == []
    assert out['recovery_censored'] is True
    assert out['verdict'] == 'INSUFFICIENT'


def test_arrival_before_send():
    data = fixture()
    data['runs'][0]['arrivals'][1]['at_ms'] = 99
    with pytest.raises(ValidationError):
        dr.analyze(data)


def test_cli(tmp_path, capsys, monkeypatch):
    path = tmp_path / 'trace.json'
    path.write_text(json.dumps(fixture()))
    assert dr.main([str(path)]) == 0
    assert json.loads(capsys.readouterr().out)['runs'][1]['verdict'] == 'REJECT'
    for content in ('{', '{}', '[' * 2000 + '0' + ']' * 2000, ' ' * (dr.MAX_INPUT_BYTES + 1)):
        path.write_text(content)
        assert dr.main([str(path)]) == 2
        assert 'invalid input:' in capsys.readouterr().err
    assert dr.main([str(tmp_path / 'missing')]) == 2
    capsys.readouterr()
    monkeypatch.setattr(sys, 'argv', ['datagram_replay.py', str(ROOT / 'datagram-fixtures/stall.json')])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / 'datagram_replay.py'), run_name='__main__')
    assert exc.value.code == 0
