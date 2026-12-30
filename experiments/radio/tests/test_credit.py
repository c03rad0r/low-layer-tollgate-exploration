"""Synthetic transition contract written before credit model implementation."""
import copy
import json
import runpy
import sys

import pytest
from credit import Model, main


def test_purchase_restart_settlement():
    m = Model('logical')
    assert m.purchase('p', 'alice', 10) == 'granted'
    assert m.purchase('p', 'alice', 10) == 'duplicate'
    with pytest.raises(ValueError):
        m.purchase('p', 'bob', 10)
    with pytest.raises(ValueError):
        m.purchase('p', 'alice', 20)
    m = Model.restore(m.snapshot())
    assert m.purchase('p', 'alice', 10) == 'duplicate'
    assert m.settle('p', False) == 'pending'
    assert m.settle('p', True) == 'settled'
    assert m.settle('p', True) == 'duplicate'
    assert m.report()['settled'] == 10
    assert m.report()['credit'] == 10
    with pytest.raises(ValueError):
        m.settle('absent', True)


def test_unpaid_local_queue_retry_and_refund():
    m = Model('logical')
    assert m.admit('f', 'alice', 32, 3, 0) == 'unpaid'
    assert m.local() == 'local_delivery_unbilled'
    m.purchase('p', 'alice', 10)
    assert m.admit('f', 'bob', 32, 3, 0) == 'unpaid'
    assert m.admit('f', 'alice', 32, 3, 0) == 'accepted'
    assert m.report()['charged'] == 2
    assert m.admit('f', 'alice', 32, 3, 0) == 'duplicate'
    assert m.tx('f', 1) == 'tx'
    assert m.tx('f', 2) == 'tx'
    assert m.report()['charged'] == 2
    assert m.report()['received_bytes'] == 0
    assert m.finish('f', False) == 'refunded_or_released'
    assert m.finish('f', False) == 'duplicate'
    assert m.report()['credit'] == 10
    assert m.report()['refunds'] == 2
    with pytest.raises(ValueError):
        m.tx('f', 3)


def test_attempt_ceiling_and_delivery():
    m = Model('attempt')
    m.purchase('p', 'alice', 10)
    assert m.admit('f', 'alice', 32, 2, 0) == 'accepted'
    assert m.report()['reserved'] == 4
    assert m.tx('f', 1000) == 'tx'
    assert m.tx('f', 1000) == 'tx'
    assert m.tx('f', 1000) == 'retry_cap'
    assert m.finish('f', True) == 'received'
    r = m.report()
    assert (r['credit'], r['charged'], r['reserved'], r['received_bytes']) == (6, 4, 0, 32)
    m = Model.restore(m.snapshot())
    assert m.finish('f', True) == 'duplicate'
    assert m.report() == r


def test_expiry_cancel_and_queue():
    m = Model('attempt')
    m.purchase('p', 'alice', 100)
    for i in range(4):
        assert m.admit(str(i), 'alice', 255, 3, 0) == 'accepted'
    assert m.admit('full', 'alice', 1, 1, 0) == 'queue_full'
    assert m.tx('0', 1001) == 'expired'
    assert m.finish('1', False) == 'refunded_or_released'
    assert m.report()['reserved'] == 12
    assert m.report()['charged'] == 0
    assert m.report()['drops'] == 2


def test_bounded_journal_and_topup():
    m = Model('logical')
    for i in range(16):
        assert m.purchase(str(i), 'alice', 1) == 'granted'
    assert m.purchase('full', 'alice', 1) == 'journal_full'
    assert m.purchase('0', 'alice', 1) == 'duplicate'
    m = Model('logical')
    m.purchase('p', 'alice', 1000)
    assert m.purchase('q', 'alice', 1) == 'exposure_cap'
    for i in range(32):
        assert m.admit(str(i), 'alice', 1, 1, i) == 'accepted'
        m.tx(str(i), i)
        m.finish(str(i), True)
    assert m.admit('full', 'alice', 1, 1, 32) == 'journal_full'
    assert m.purchase('renew', 'alice', 1) == 'exposure_cap'
    m.settle('p', True)
    assert m.purchase('renew', 'alice', 1) == 'granted'
    assert m.report()['received_bytes'] == 32


def test_exhaustion_and_renew():
    m = Model('logical')
    m.purchase('p', 'alice', 2)
    m.admit('f', 'alice', 32, 1, 0)
    m.tx('f', 0)
    m.finish('f', True)
    assert m.admit('g', 'alice', 32, 1, 0) == 'unpaid'
    assert m.purchase('new', 'alice', 2) == 'granted'
    assert m.admit('g', 'alice', 32, 1, 0) == 'accepted'


def test_airtime_separate():
    m = Model('airtime')
    m.purchase('p', 'alice', 100)
    m.admit('f', 'alice', 1, 3, 0)
    assert m.report()['reserved'] == 30
    m.tx('f', 0)
    m.finish('f', False)
    assert m.report()['charged'] == 10
    assert m.report()['credit'] == 90
    assert m.report()['reserved'] == 0


@pytest.mark.parametrize('operation', [
    lambda m: m.purchase('', 'alice', 2), lambda m: m.purchase('p', '', 2),
    lambda m: m.purchase('p', 'alice', True), lambda m: m.purchase('p', 'alice', 0),
    lambda m: m.admit('f', 'alice', 256, 1, 0),
    lambda m: m.admit('f', 'alice', 1, 4, 0),
    lambda m: m.admit('f', 'alice', 1, 1, -1),
    lambda m: m.tx('absent', 0), lambda m: m.finish('absent', True),
    lambda m: m.settle('p', 1), lambda m: m.finish('f', 1)])
def test_invalid(operation):
    with pytest.raises(ValueError):
        operation(Model('logical'))


def test_conflicts():
    with pytest.raises(ValueError):
        Model('both')
    m = Model('logical')
    m.purchase('p', 'alice', 10)
    m.admit('f', 'alice', 1, 1, 5)
    with pytest.raises(ValueError):
        m.admit('f', 'alice', 2, 1, 5)
    with pytest.raises(ValueError):
        m.tx('f', 4)
    with pytest.raises(ValueError):
        m.finish('f', True)
    assert m.report()['charged'] == 2
    m.finish('f', False)
    assert m.report()['charged'] == 0


def test_every_transition_restart():
    m = Model('attempt')
    for action in [lambda: m.purchase('p', 'alice', 10),
                   lambda: m.admit('f', 'alice', 32, 3, 0),
                   lambda: m.tx('f', 2), lambda: m.finish('f', True),
                   lambda: m.settle('p', True)]:
        action()
        report = m.report()
        m = Model.restore(m.snapshot())
        assert m.report() == report


def test_cli(tmp_path, capsys, monkeypatch):
    path = tmp_path / 'events.json'
    path.write_text(json.dumps({'tariff': 'logical', 'events': [
        ['purchase', 'p', 'alice', 10], ['admit', 'f', 'alice', 32, 2, 0],
        ['tx', 'f', 1], ['finish', 'f', True], ['settle', 'p', True]]}))
    assert main([str(path)]) == 0
    assert json.loads(capsys.readouterr().out)['charged'] == 2
    path.write_text('{')
    assert main([str(path)]) == 2
    assert 'invalid' in capsys.readouterr().err
    path.write_text(json.dumps({'tariff': 'logical', 'events': [['snapshot']]}))
    assert main([str(path)]) == 2
    path.unlink()
    assert main([str(path)]) == 2
    monkeypatch.setattr(sys, 'argv', ['credit.py', str(path)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('credit', run_name='__main__')
    assert exc.value.code == 2
