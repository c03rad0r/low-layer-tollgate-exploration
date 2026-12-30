"""RF2 preimplementation synthetic reservation contract."""
import json
import runpy
import sys
import pytest
from upstream import compare, main


def fixture():
    return dict(customer_credit=[10, 10], upstream_credit=[6, 2], pool=8,
                reserve=2, downstream_price=2, upstream_price=1,
                requests=[0, 1, 0, 1], upstream_up=[True, False, True, True],
                scopes=['link-ab', 'link-bc'])


def test_modes():
    rows = compare(fixture())
    assert rows['direct']['upstream_remaining'] == [4, 1]
    assert rows['pooled']['upstream_remaining'] == 5
    assert rows['customer_tabs']['upstream_remaining'] == [4, 2]
    assert rows['direct']['outcomes'] == ['served', 'retry_after', 'served', 'served']
    assert rows['customer_tabs']['outcomes'] == ['served', 'retry_after', 'served', 'upstream_exhausted']
    for r in rows.values():
        assert r['downstream_remaining'][0] == 6
        assert r['refund_due'] == 2
        assert r['downstream_charged'] + sum(r['downstream_remaining']) == 20
        assert r['upstream_charged'] + r['stranded_upstream'] == 8


def test_exhaustion():
    f = fixture()
    f.update(customer_credit=[0, 2], pool=2, upstream_credit=[2, 0],
             requests=[0, 1, 1], upstream_up=[True] * 3)
    r = compare(f)
    assert r['pooled']['outcomes'] == ['downstream_exhausted', 'upstream_exhausted', 'upstream_exhausted']
    assert r['direct']['outcomes'] == ['downstream_exhausted', 'upstream_exhausted', 'upstream_exhausted']


@pytest.mark.parametrize('changes', [dict(scopes=['e2e', 'link-bc']),
    dict(scopes=['link-ab', 'link-ab']), dict(pool=9), dict(requests=[2]),
    dict(upstream_up=[]), dict(customer_credit=[True, 1]), dict(reserve=-1),
    dict(upstream_price=0), dict(requests=[0] * 257),
    dict(customer_credit=[1]), dict(upstream_up=[1, False, True, True])])
def test_invalid(changes):
    f = fixture()
    f.update(changes)
    with pytest.raises(ValueError):
        compare(f)


def test_cli(tmp_path, capsys, monkeypatch):
    p = tmp_path / 'f.json'
    p.write_text(json.dumps(fixture()))
    assert main([str(p)]) == 0
    assert 'pooled' in json.loads(capsys.readouterr().out)
    p.write_text('{}')
    assert main([str(p)]) == 2
    assert 'invalid' in capsys.readouterr().err
    p.write_text(' ' * 65537)
    assert main([str(p)]) == 2
    p.unlink()
    monkeypatch.setattr(sys, 'argv', ['upstream.py', str(p)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('upstream', run_name='__main__')
    assert exc.value.code == 2
