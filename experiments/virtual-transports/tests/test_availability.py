"""R3 contract/unit/CLI tests, authored before implementation."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest
import availability as a

ROOT = Path(__file__).resolve().parents[1]


def data(samples=None):
    return dict(version=1, fixture='synthetic', window_s=[0, 10],
                workload='continuous-download', direction='a-to-b',
                thresholds=dict(min_rate_mbps=5, max_latency_ms=50, sustained_recovery_s=2),
                scenarios=[dict(id='independent', fault_model='independent',
                                dependencies=['common-terminator'], faults=[],
                                runs=[dict(mode='single-a', outcome='completed', delivered_bytes=100,
                                           session_survived=True, samples=samples or [sample(0, 10)])])])


def sample(start, end, rate=5, latency=50):
    return dict(start_s=start, end_s=end, rate_mbps=rate, latency_ms=latency)


def report(d):
    return a.analyze(d)['scenarios'][0]['runs'][0]


def test_thresholds_denominators_and_zero():
    r = report(data([sample(0, 2), sample(2, 4, 4), sample(4, 6, 8, 51),
                     sample(6, 8, None), sample(8, 10, 8, None)]))
    assert (r['available_s'], r['unavailable_s'], r['unknown_s']) == (2, 4, 4)
    assert r['availability_window_fraction'] == .2
    assert r['availability_observed_fraction'] == 1 / 3
    d = data([sample(0, 10, None, None)])
    d['scenarios'][0]['runs'][0].update(outcome='failed', delivered_bytes=0, session_survived=False)
    r = report(d)
    assert r['availability_observed_fraction'] is None
    assert r['zero_delivery'] is True and r['outcome'] == 'failed'
    assert r['outages'] == [] and r['p95_completed_interruption_s'] is None
    assert report(data([sample(0, 10, 0)]))['availability_window_fraction'] == 0


def test_sustained_recovery_transients_and_censoring():
    r = report(data([sample(0, 1, 0), sample(1, 2), sample(2, 3, 0),
                     sample(3, 4), sample(4, 5), sample(5, 6, 0),
                     sample(6, 7, None), sample(7, 8, 0), sample(8, 9), sample(9, 10, 0)]))
    assert r['outages'] == [
        dict(start_s=0, end_s=3, duration_s=3, recovery_confirmed_s=5, censored=False),
        dict(start_s=5, end_s=6, duration_s=1, recovery_confirmed_s=None, censored=True),
        dict(start_s=7, end_s=10, duration_s=3, recovery_confirmed_s=None, censored=True)]
    assert r['p50_completed_interruption_s'] == r['p95_completed_interruption_s'] == 3
    assert r['outage_count'] == 3
    assert report(data([sample(0, 8, 0), sample(8, 10)]))['outages'][0]['recovery_confirmed_s'] == 10


@pytest.mark.parametrize('mutate', [
    lambda d: d.update(version=2), lambda d: d.update(extra=True),
    lambda d: d.update(fixture='live'), lambda d: d.update(window_s=[10, 0]),
    lambda d: d['thresholds'].update(min_rate_mbps=0),
    lambda d: d['thresholds'].update(sustained_recovery_s=0),
    lambda d: d['scenarios'][0]['runs'][0]['samples'][0].update(rate_mbps=-1),
    lambda d: d['scenarios'][0]['runs'][0]['samples'][0].update(latency_ms=float('inf')),
    lambda d: d['scenarios'][0]['runs'][0]['samples'][0].update(rate_mbps=float('nan')),
    lambda d: d['scenarios'][0]['runs'][0]['samples'][0].update(start_s=1),
    lambda d: d['scenarios'][0]['runs'][0]['samples'][0].update(end_s=9),
    lambda d: d['scenarios'][0]['runs'][0].update(samples=[sample(0, 6), sample(5, 10)]),
    lambda d: d['scenarios'][0]['runs'][0].update(samples=[sample(0, 6), sample(7, 10)]),
    lambda d: d['scenarios'][0]['runs'][0].update(samples=[sample(0, 0), sample(0, 10)]),
    lambda d: d['scenarios'].append(copy.deepcopy(d['scenarios'][0])),
    lambda d: d['scenarios'][0]['runs'].append(copy.deepcopy(d['scenarios'][0]['runs'][0])),
    lambda d: d['scenarios'][0]['faults'].append(dict(at_s=11, leg='a', action='loss')),
    lambda d: d['scenarios'][0]['faults'].append(dict(at_s=-1, leg='a', action='loss')),
])
def test_invalid_contract(mutate):
    d = data()
    mutate(d)
    with pytest.raises(a.ValidationError):
        a.analyze(d)


def test_fixture_exact_output_and_comparisons():
    d = json.loads((ROOT / 'availability-fixtures/replay.json').read_text())
    result = a.analyze(d)
    assert result == json.loads((ROOT / 'availability-fixtures/expected.json').read_text())
    assert result['scenarios'][0]['static_backup_minus_single_window_fraction'] == {'single-a': .4, 'single-b': .2}
    assert result['scenarios'][1]['static_backup_minus_single_window_fraction'] == {'single-a': 0, 'single-b': 0}
    assert result['scenarios'][2]['static_backup_minus_single_window_fraction'] is None
    assert 'No SLA' in result['limitation']
    assert a.analyze(data())['scenarios'][0]['static_backup_minus_single_window_fraction'] is None
    d['scenarios'][0]['runs'] = [d['scenarios'][0]['runs'][2]]
    assert a.analyze(d)['scenarios'][0]['static_backup_minus_single_window_fraction'] == {}


def test_cli(tmp_path, monkeypatch, capsys):
    source = ROOT / 'availability-fixtures/replay.json'
    result = subprocess.run([sys.executable, str(ROOT / 'availability.py'), str(source)], capture_output=True, text=True)
    assert result.returncode == 0
    assert json.loads(result.stdout) == a.analyze(json.loads(source.read_text()))
    for contents in ('{', '{}', '{"x": NaN}'):
        bad = tmp_path / 'bad.json'
        bad.write_text(contents)
        assert a.main([str(bad)]) == 2
        assert 'invalid input:' in capsys.readouterr().err
    assert a.main([str(tmp_path / 'absent')]) == 2
    capsys.readouterr()
    monkeypatch.setattr(sys, 'argv', ['availability.py', str(source)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / 'availability.py'), run_name='__main__')
    assert exc.value.code == 0
    assert json.loads(capsys.readouterr().out) == a.analyze(json.loads(source.read_text()))
