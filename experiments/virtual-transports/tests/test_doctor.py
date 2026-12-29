"""Deterministic contract, negative, analysis and subprocess acceptance tests."""
import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest
from jsonschema import ValidationError

import bond_doctor as d

ROOT = Path(__file__).resolve().parents[1]


def evidence():
    return json.loads((ROOT / 'fixtures/symmetric.json').read_text())


def test_contract_and_baseline():
    data = evidence()
    d.validate(data)
    report = d.analyze(data)
    assert report['groups'][0]['speed']['status'] == 'PASS'
    assert report['groups'][0]['resilience']['status'] == 'PASS'
    assert report['groups'][0]['economics']['status'] == 'PASS'
    assert report['groups'][0]['combined_claim'] is True
    assert report['groups'][0]['speed']['paired_blocks'] == 10
    assert report['runs'][3]['classification'] == 'bond-observed'
    assert report['runs'][3]['headroom_mbps'] == 50
    assert report['runs'][3]['msat_per_delivered_GB'] == 1200
    assert report['runs'][3]['msat_per_delivered_GiB'] == pytest.approx(1288.4901888)


@pytest.mark.parametrize('mutate', [
    lambda x: x.update(version=2),
    lambda x: x.update(secret='not allowed'),
    lambda x: x['runs'][0].update(mode='arbitrary'),
    lambda x: x['runs'][0]['goodput'].update(value=-1),
    lambda x: x['runs'][0]['goodput'].update(unit='bytes'),
    lambda x: x['runs'][0]['goodput'].update(status='missing'),
    lambda x: x['runs'][0]['goodput'].update(value=None),
    lambda x: x['runs'][0].pop('endpoint'),
    lambda x: x['runs'][0].update(direction='unknown'),
    lambda x: x['runs'][0]['quote'].update(buyer_msat=-1),
])
def test_schema_rejects(mutate):
    data = evidence()
    mutate(data)
    with pytest.raises(ValidationError):
        d.validate(data)


@pytest.mark.parametrize('field,value,classification', [
    ('negotiated', False, 'no-provable-bond'),
    ('fallback', True, 'no-provable-bond'),
    ('observed_route', 'other', 'wrong-egress'),
    ('status', 'stale', 'insufficient-evidence'),
])
def test_socket_negatives(field, value, classification):
    data = evidence()
    data['runs'][3]['socket'][field] = value
    assert d.analyze(data)['runs'][3]['classification'] == classification


@pytest.mark.parametrize('change', ['backup', 'idle', 'reset', 'missing', 'device', 'address', 'role', 'one'])
def test_subflow_negatives(change):
    data = evidence()
    flow = data['runs'][3]['socket']['subflows'][1]
    if change == 'backup':
        flow['role'] = 'backup'
    elif change == 'idle':
        flow['end_bytes'] = flow['start_bytes']
    elif change == 'reset':
        flow['reset'] = True
    elif change == 'missing':
        flow['status'] = 'missing'
    elif change == 'device':
        flow['observed_device'] = 'wrong'
    elif change == 'address':
        flow['observed_address_class'] = 'wrong'
    elif change == 'role':
        flow['role'] = 'unexpected'
    else:
        data['runs'][3]['socket']['subflows'].pop()
    result = d.analyze(data)['runs'][3]
    expected = 'present-but-idle-or-backup'
    if change in ('reset', 'missing'):
        expected = 'insufficient-evidence'
    if change in ('device', 'address', 'role'):
        expected = 'wrong-egress'
    if change == 'one':
        expected = 'no-provable-bond'
    assert result['classification'] == expected


def test_regressions_and_hypotheses():
    data = evidence()
    for r in data['runs']:
        if r['mode'] in ('relay-a', 'relay-b'):
            r['goodput']['value'] = 40
        if r['mode'] == 'bond':
            r['goodput']['value'] = 20
            r['loaded_rtt']['value'] = 100
            r['hints'] = ['shared-bottleneck', 'asymmetric-rtt', 'mtu', 'cpu', 'capacity-cap']
    group = d.analyze(data)['groups'][0]
    assert group['speed']['status'] == 'FAIL'
    assert group['speed']['relay_only_regression'] is True
    assert group['speed']['bonded_regression'] is True
    assert 'shared-bottleneck' in d.analyze(data)['runs'][3]['hypotheses']
    assert group['combined_claim'] is False


@pytest.mark.parametrize('change', ['unmatched', 'missing-mode', 'duplicate', 'sessions', 'stale', 'unsupported', 'zero', 'fallback'])
def test_insufficient_speed(change):
    data = evidence()
    if change == 'unmatched':
        data['runs'][3]['target'] = 'different-receiver'
    elif change == 'missing-mode':
        data['runs'].pop()
    elif change == 'duplicate':
        data['runs'].append(copy.deepcopy(data['runs'][0]))
    elif change == 'sessions':
        for r in data['runs']:
            r['session'] = 'one'
    elif change in ('stale', 'unsupported'):
        data['runs'][3]['goodput'].update(status=change, value=None)
    elif change == 'zero':
        data['runs'][1]['goodput']['value'] = 0
        data['runs'][2]['goodput']['value'] = 0
    else:
        data['runs'][3]['socket']['fallback'] = True
    assert d.analyze(data)['groups'][0]['speed']['status'] == 'INSUFFICIENT'


def test_directions_are_not_pooled():
    data = evidence()
    reverse = copy.deepcopy(data['runs'])
    for r in reverse:
        r['direction'] = 'reverse'
        if r['mode'] == 'bond':
            r['goodput']['value'] = 50
    data['runs'] += reverse
    groups = d.analyze(data)['groups']
    assert [g['speed']['status'] for g in groups] == ['PASS', 'FAIL']


@pytest.mark.parametrize('change', ['gap', 'dead', 'correlated', 'unknown', 'none'])
def test_resilience(change):
    data = evidence()
    event = data['runs'][3]['failures'][0]
    if change == 'gap':
        event['interruption_s'] = 20
    elif change == 'dead':
        event['survived'] = False
    elif change == 'correlated':
        event['kind'] = 'correlated'
    elif change == 'unknown':
        event['status'] = 'missing'
    else:
        for r in data['runs']:
            r['failures'] = []
    result = d.analyze(data)['groups'][0]['resilience']
    assert result['status'] == ('FAIL' if change in ('gap', 'dead') else 'INSUFFICIENT')
    if change == 'correlated':
        assert result['correlated_events'] == 1


@pytest.mark.parametrize('change', ['buyer', 'seller', 'meter', 'budget', 'unauthorized', 'stale', 'zero'])
def test_economics(change):
    data = evidence()
    r = data['runs'][3]
    if change == 'buyer':
        r['quote']['buyer_msat'] += 10
    elif change == 'seller':
        r['quote']['seller_msat'] += 10
    elif change == 'meter':
        r['quote']['meter_bytes'] += 100
    elif change == 'budget':
        r['quote']['budget_msat'] = 0
    elif change == 'unauthorized':
        r['quote']['authorized'] = False
    elif change == 'stale':
        r['quote']['status'] = 'stale'
    else:
        r['delivered_bytes'] = 0
    report = d.analyze(data)
    if change == 'zero':
        assert report['runs'][3]['msat_per_delivered_GB'] is None
    else:
        assert report['groups'][0]['economics']['status'] == ('INSUFFICIENT' if change == 'stale' else 'FAIL')


def test_headroom_unknown_idle_shared_and_reset():
    data = evidence()
    for r in data['runs']:
        r['capacity'].update(status='missing', value=None)
    assert d.analyze(data)['runs'][0]['headroom_mbps'] is None
    r = data['runs'][0]
    r['capacity'].update(status='ok', value=10)
    r['carried']['value'] = 20
    assert d.analyze(data)['runs'][0]['headroom_mbps'] == -10
    r['carried']['value'] = 0
    assert d.analyze(data)['runs'][0]['utilization'] == 0
    r['capacity']['value'] = 0
    assert d.analyze(data)['runs'][0]['utilization'] is None
    r['capacity']['value'] = 100
    r['carried'].update(status='stale', value=None)
    assert d.analyze(data)['runs'][0]['headroom_mbps'] is None


def test_metrics_bounded_and_missing_not_zero():
    data = evidence()
    data['runs'][-4]['goodput'].update(status='missing', value=None)
    text = d.metrics(data)
    assert 'run_id' not in text and 'target=' not in text and 'session=' not in text
    assert 'bond_sample_available{fixture="synthetic",direction="forward",mode="direct",leg="aggregate"} 0' in text
    assert 'bond_goodput_mbps{fixture="synthetic",direction="forward",mode="direct",leg="aggregate"}' not in text
    assert 'bond_goodput_mbps' in text
    assert 'bond_headroom_mbps' in text


@pytest.mark.parametrize('args,code,needle', [
    (['fixtures/symmetric.json'], 0, 'combined_claim'),
    (['fixtures/symmetric.json', '--metrics'], 0, 'bond_goodput_mbps'),
    (['fixtures/invalid.json'], 2, 'error'),
    (['fixtures/absent.json'], 2, 'error'),
    (['--bad'], 2, 'usage'),
])
def test_cli(args, code, needle):
    p = subprocess.run([sys.executable, 'bond_doctor.py', *args], cwd=ROOT, text=True, capture_output=True)
    assert p.returncode == code
    assert needle in p.stdout + p.stderr


def test_cli_invalid_contract(tmp_path):
    path = tmp_path / 'bad.json'
    path.write_text('{}')
    assert d.main([str(path)]) == 2


def test_cli_in_process(capsys):
    assert d.main([str(ROOT / 'fixtures/symmetric.json')]) == 0
    assert 'combined_claim' in capsys.readouterr().out
    assert d.main([str(ROOT / 'fixtures/symmetric.json'), '--metrics']) == 0
    assert 'bond_goodput_mbps' in capsys.readouterr().out


def test_fixture_variants():
    for path in (ROOT / 'fixtures').glob('*.json'):
        if path.name != 'invalid.json':
            d.validate(json.loads(path.read_text()))
    dashboard = json.loads((ROOT / 'grafana-offline.json').read_text())
    assert dashboard['panels']


def test_helpers():
    assert d.percentile([1, 3], .5) == 2
    assert d.percentile([1], .95) == 1
    assert d.reading({'status': 'ok', 'value': 3}) == 3
    assert d.reading({'status': 'missing', 'value': None}) is None


def test_recovery_and_latency_fail():
    data = evidence()
    for r in data['runs']:
        if r['mode'] == 'bond':
            r['failures'][0]['recovered_mbps'] = 0
            r['loaded_rtt']['value'] = 100
    report = d.analyze(data)['groups'][0]
    assert report['speed']['status'] == 'FAIL'
    assert report['resilience']['status'] == 'FAIL'


def test_no_runs_and_no_failures():
    data = evidence()
    data['runs'] = []
    with pytest.raises(ValidationError):
        d.validate(data)


def test_missing_latency_and_tunnel():
    data = evidence()
    data['runs'][3]['loaded_rtt'].update(status='missing', value=None)
    assert d.analyze(data)['groups'][0]['speed']['status'] == 'INSUFFICIENT'
    data = evidence()
    data['runs'][3]['tunnel'] = 'other-tunnel'
    assert d.analyze(data)['groups'][0]['speed']['status'] == 'INSUFFICIENT'
