"""VT-04 synthetic acceptance/expiry settlement contract, not cryptographic proof."""
import json
import runpy
import sys
import pytest
from postage import Postage, main


def receipt(**changes):
    return dict(transfer='t1', recipient='dest', commitment='fixture-digest', quote='q1',
                expiry=100, verified=True, **changes)


def test_exactly_once_and_restart():
    m = Postage()
    m.lock('t1', 'dest', 'fixture-digest', 'q1', 100, 10)
    assert m.accept(receipt(), 99) == 'accepted'
    m = Postage.restore(m.snapshot())
    assert m.accept(receipt(), 99) == 'duplicate'
    assert m.settle('t1', False, 101) == 'pending'
    assert m.settle('t1', True, 101) == 'paid'
    assert m.settle('t1', True, 102) == 'duplicate'
    assert m.report() == dict(locked=0, paid=10, refunded=0, total=10)


@pytest.mark.parametrize('field,value', [('recipient', 'other'), ('commitment', 'wrong'),
    ('quote', 'other'), ('expiry', 99), ('verified', False), ('transfer', 'missing')])
def test_wrong_receipt(field, value):
    m = Postage()
    m.lock('t1', 'dest', 'fixture-digest', 'q1', 100, 10)
    r = receipt()
    r[field] = value
    assert m.accept(r, 1) == 'rejected'
    assert m.settle('t1', True, 100) == 'refunded'
    assert m.accept(receipt(), 101) == 'rejected'
    assert m.report()['paid'] == 0


def test_refusal_missing_and_delayed():
    m = Postage()
    assert m.lock('t1', 'dest', 'fixture-digest', 'q1', 100, 10) == 'locked'
    assert m.lock('t1', 'dest', 'fixture-digest', 'q1', 100, 10) == 'duplicate'
    assert m.settle('t1', True, 99) == 'pending'
    assert m.accept(receipt(), 100) == 'rejected'
    assert m.settle('t1', False, 100) == 'refunded'
    assert m.settle('t1', True, 101) == 'duplicate'
    assert m.report()['refunded'] == 10


def test_caps_conflicts_and_invalid():
    m = Postage()
    m.lock('t1', 'dest', 'fixture-digest', 'q1', 100, 10)
    with pytest.raises(ValueError):
        m.lock('t1', 'dest', 'different', 'q1', 100, 10)
    for i in range(1, 16):
        m.lock(str(i), 'dest', 'd', 'q', 100, 1)
    assert m.lock('full', 'dest', 'd', 'q', 100, 1) == 'journal_full'
    m = Postage()
    m.lock('t1', 'dest', 'd', 'q', 100, 1000)
    assert m.lock('next', 'dest', 'd', 'q', 100, 1) == 'exposure_cap'
    with pytest.raises(ValueError):
        m.settle('absent', True, 100)
    with pytest.raises(ValueError):
        m.settle('t1', 1, 100)
    with pytest.raises(ValueError):
        m.accept({}, 1)
    with pytest.raises(ValueError):
        m.lock('bad', 'dest', 'd', 'q', 100, True)


def test_cli(tmp_path, capsys, monkeypatch):
    p = tmp_path / 'p'
    p.write_text(json.dumps([['lock', 't1', 'dest', 'fixture-digest', 'q1', 100, 10],
                            ['accept', receipt(), 1], ['settle', 't1', True, 2]]))
    assert main([str(p)]) == 0
    assert json.loads(capsys.readouterr().out)['paid'] == 10
    p.write_text(json.dumps([['snapshot']]))
    assert main([str(p)]) == 2
    assert 'invalid' in capsys.readouterr().err
    p.write_text(' ' * 65537)
    assert main([str(p)]) == 2
    p.write_text(json.dumps([] * 257))
    assert main([str(p)]) == 0
    p.write_text(json.dumps([['settle']] * 257))
    assert main([str(p)]) == 2
    p.unlink()
    monkeypatch.setattr(sys, 'argv', ['postage.py', str(p)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('postage', run_name='__main__')
    assert exc.value.code == 2
