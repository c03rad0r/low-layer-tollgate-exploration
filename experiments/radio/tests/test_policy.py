"""RF3 local fixture quote-policy contract, written first."""
import json
import runpy
import sys
import pytest
from policy import select, main


def quote(name='cheap', **changes):
    q = dict(name=name, unit='attempt', price=2, valid_until=100, credit=20,
             healthy=True, authorized=True, retry_cap=3, predicted_attempts=1,
             actual_attempts=2, delivered_bytes=32)
    q.update(changes)
    return q


def test_select_and_caps():
    offers = [quote('fixed', price=5), quote()]
    fixed = select(offers, 0, 20, 'fixed', False)
    price = select(offers, 0, 20, 'fixed', True)
    assert (fixed['selected'], fixed['reserved'], fixed['charged']) == ('fixed', 15, 10)
    assert (price['selected'], price['reserved'], price['charged']) == ('cheap', 6, 4)
    assert price['predicted_spend_per_byte'] == 2 / 32
    assert price['actual_spend_per_byte'] == 4 / 32
    assert price['released'] == 2
    assert select(offers, 0, 5, 'fixed', False)['selected'] is None
    assert select(offers, 0, 5, 'fixed', True)['selected'] is None


@pytest.mark.parametrize('change', [dict(valid_until=0), dict(unit='unknown'),
    dict(credit=0), dict(healthy=False), dict(authorized=False), dict(price=None)])
def test_ineligible(change):
    assert select([quote(**change)], 1, 100, 'cheap', True)['selected'] is None


def test_zero_delivery_and_tie():
    r = select([quote(delivered_bytes=0), quote('other')], 0, 100, 'cheap', True)
    assert r['selected'] == 'cheap'
    assert r['actual_spend_per_byte'] is None
    assert r['zero_delivery'] is True
    assert select([quote()], 0, 100, 'missing', False)['selected'] is None


@pytest.mark.parametrize('offers,now,cap', [([quote(), quote()], 0, 100),
    ([quote(actual_attempts=4)], 0, 100), ([quote(price=-1)], 0, 100),
    ([quote(retry_cap=0)], 0, 100), ([quote(credit=True)], 0, 100),
    ([quote(healthy=1)], 0, 100), ([quote(predicted_attempts=4)], 0, 100),
    ([quote()], -1, 100), ([quote()], 0, -1), ([quote()] * 17, 0, 100),
    ([{}], 0, 100)])
def test_invalid(offers, now, cap):
    with pytest.raises(ValueError):
        select(offers, now, cap, 'cheap', True)


def test_cli(tmp_path, capsys, monkeypatch):
    p = tmp_path / 'q'
    p.write_text(json.dumps(dict(offers=[quote()], now=0, cap=100, fixed='cheap', price_aware=True)))
    assert main([str(p)]) == 0
    assert json.loads(capsys.readouterr().out)['selected'] == 'cheap'
    p.write_text('{}')
    assert main([str(p)]) == 2
    assert 'invalid' in capsys.readouterr().err
    p.write_text(' ' * 65537)
    assert main([str(p)]) == 2
    p.unlink()
    monkeypatch.setattr(sys, 'argv', ['policy.py', str(p)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('policy', run_name='__main__')
    assert exc.value.code == 2
