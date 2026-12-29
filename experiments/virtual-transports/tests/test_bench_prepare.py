"""R2 file-only planning contract; tests precede implementation."""
import copy
import json
from pathlib import Path
import runpy
import sys

import pytest
import bench_prepare as b

ROOT = Path(__file__).resolve().parents[1]


def template():
    return json.loads((ROOT / 'bench-manifest.json').read_text())


def test_frozen_plan_replay():
    data = template()
    plan = b.replay(data)
    assert plan == b.replay(copy.deepcopy(data))
    assert plan['status'] == 'PREPARATION ONLY; hardware NOT RUN'
    runs = plan['runs']
    assert len(runs) == 960
    assert len({r['evidence_prefix'] for r in runs}) == 960
    assert {r['profile'] for r in runs} == {'symmetric', 'asymmetric', 'shared'}
    assert {r['direction'] for r in runs} == {'forward', 'reverse'}
    assert {r['streams'] for r in runs} == {1, 4}
    for i in range(0, len(runs), 4):
        block = runs[i:i + 4]
        assert {r['mode'] for r in block} == set(data['modes'])
        assert len({(r['session'], r['block'], r['profile'], r['direction'], r['streams']) for r in block}) == 1
        assert [r['mode'] for r in block] == data['modes'][(i // 4) % 4:] + data['modes'][:(i // 4) % 4]
        assert all(r['faults'] == [] for r in block)
    assert len(plan['fault_trials']) == 240
    assert all(t['events'] == data['fault_timeline'] for t in plan['fault_trials'])
    assert all(t['excluded_from_speed_pairs'] for t in plan['fault_trials'])
    assert all(r['evidence_prefix'].startswith('VT-01/synthetic-r2/') for r in runs)
    assert not any(c['status'] != 'NOT RUN' for c in plan['capabilities'])


@pytest.mark.parametrize('mutate', [
    lambda d: d.update(extra=True), lambda d: d.update(version=2),
    lambda d: d.update(modes=['both']), lambda d: d.update(blocks_per_session=4),
    lambda d: d['workload'].update(duration_s=0),
    lambda d: d.update(fixture_class='live'),
    lambda d: d['fault_timeline'][0].update(action='execute'),
])
def test_reject_unfrozen_contract(mutate):
    data = template()
    mutate(data)
    with pytest.raises(b.ValidationError):
        b.replay(data)


def test_cli_success(capsys):
    assert b.main([str(ROOT / 'bench-manifest.json')]) == 0
    assert json.loads(capsys.readouterr().out) == b.replay(template())


@pytest.mark.parametrize('kind', ['missing', 'json', 'contract'])
def test_cli_errors(tmp_path, capsys, kind):
    path = tmp_path / 'input.json'
    if kind == 'json':
        path.write_text('{')
    if kind == 'contract':
        path.write_text('{}')
    assert b.main([str(path)]) == 2
    assert 'invalid preparation manifest:' in capsys.readouterr().err


def test_entrypoint(monkeypatch, capsys):
    monkeypatch.setattr(sys, 'argv', ['bench_prepare.py', str(ROOT / 'bench-manifest.json')])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(ROOT / 'bench_prepare.py'), run_name='__main__')
    assert exc.value.code == 0
    assert len(json.loads(capsys.readouterr().out)['runs']) == 960
