import runpy
import sys

import pytest

from test_doctor import ROOT, evidence
import bond_doctor as d


def test_entrypoint(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['bond_doctor.py', str(ROOT / 'fixtures/symmetric.json')])
    with pytest.raises(SystemExit) as result:
        runpy.run_path(str(ROOT / 'bond_doctor.py'), run_name='__main__')
    assert result.value.code == 0


def test_reset_metrics_omits_progress():
    data = evidence()
    flow = data['runs'][-1]['socket']['subflows'][1]
    flow['reset'] = True
    text = d.metrics(data)
    assert 'bond_subflow_sample_available{fixture="synthetic",direction="forward",mode="bond",leg="b"} 0' in text
    assert 'bond_subflow_progress_bytes{fixture="synthetic",direction="forward",mode="bond",leg="b"}' not in text


def test_negative_counter_and_zero_wire():
    data = evidence()
    data['runs'][3]['socket']['subflows'][1]['end_bytes'] = 0
    data['runs'][3]['socket']['subflows'][1]['start_bytes'] = 1
    data['runs'][3]['wire_bytes'] = 0
    assert d.analyze(data)['runs'][3]['classification'] == 'insufficient-evidence'
    assert d.analyze(data)['runs'][3]['payload_efficiency'] is None


def test_quote_direction_and_allowance():
    data = evidence()
    data['runs'][3]['quote']['direction'] = 'reverse'
    assert d.analyze(data)['groups'][0]['economics']['status'] == 'FAIL'
    data['runs'][3]['quote']['direction'] = 'forward'
    data['runs'][3]['quote']['control_allowance_bytes'] = data['runs'][3]['quote']['meter_bytes']
    data['runs'][3]['quote']['buyer_msat'] = 0
    data['runs'][3]['quote']['seller_msat'] = 0
    assert d.analyze(data)['groups'][0]['economics']['status'] == 'PASS'
