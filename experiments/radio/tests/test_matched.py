"""RF1 corrective contract: authored before matched replay implementation."""
import json
import runpy
import sys

import pytest
from matched import SCHEDULE, main, replay


def test_matched_schedule_accounting_and_checkpoints():
    result = replay()
    assert result['schedule'] == [list(event) for event in SCHEDULE]
    arms = result['arms']
    assert set(arms) == {'unpaid', 'logical', 'attempt', 'airtime'}
    for name, arm in arms.items():
        assert len(arm['trace']) == len(SCHEDULE)
        assert arm['final']['tx_attempts'] == 6
        assert arm['final']['received_bytes'] == 96
        assert arm['final']['drops'] == 3
        assert arm['final']['reserved'] == 0
        for row in arm['trace']:
            r = row['report']
            assert r['purchased'] == r['credit'] + r['reserved'] + r['charged']
            assert r['purchased'] == r['settled'] + r['outstanding']
            control = arms['unpaid']['trace'][row['step']]['report']
            for field in ('tx_attempts', 'received_bytes', 'drops'):
                assert r[field] == control[field]
        if name != 'unpaid':
            assert arm['checkpoint_count'] == len(SCHEDULE)
            assert arm['suffix_transition_comparisons'] == len(SCHEDULE) * (len(SCHEDULE) - 1) // 2
    for field in ('purchased', 'settled', 'outstanding', 'credit', 'charged',
                  'refunds', 'reserved_added', 'released'):
        assert arms['unpaid']['final'][field] == 0
    expected = {'logical': (4, 6, 0, 0), 'attempt': (12, 0, 24, 12),
                'airtime': (60, 0, 120, 60)}
    for tariff, values in expected.items():
        r = arms[tariff]['final']
        assert (r['charged'], r['refunds'], r['reserved_added'], r['released']) == values
        assert (r['purchased'], r['settled'], r['outstanding']) == (200, 200, 0)
        assert r['credit'] == 200 - r['charged']
    logical = arms['logical']['trace']
    assert logical[1]['report']['charged'] == 2  # acceptance, not TX
    assert any(row['outcome'] == 'expired' for row in logical)
    assert any(row['outcome'] == 'retry_cap' for row in logical)
    assert any(row['outcome'] == 'duplicate' for row in logical)


def test_deterministic_and_independent():
    first = replay()
    assert first == replay()
    first['arms']['logical']['trace'][0]['report']['credit'] = -1
    assert replay()['arms']['logical']['trace'][0]['report']['credit'] == 200


def test_cli(capsys, monkeypatch):
    assert main([]) == 0
    assert json.loads(capsys.readouterr().out) == replay()
    monkeypatch.setattr(sys, 'argv', ['matched.py'])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('matched', run_name='__main__')
    assert exc.value.code == 0
    assert json.loads(capsys.readouterr().out) == replay()
    with pytest.raises(SystemExit) as exc:
        main(['unexpected'])
    assert exc.value.code == 2
