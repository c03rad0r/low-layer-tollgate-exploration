"""RF0 arithmetic and CLI contract; no radio or cryptographic verification."""
import json
from pathlib import Path
import runpy
import sys

import pytest
from feasibility import ledger, main


def row(**changes):
    return dict(cap=255, overhead=40, payload=400, fragment=8, startup=600,
                renewal=100, messages=10, queue_bytes=1024, journal_bytes=4096,
                frame_airtime_us=None, **changes)


def test_known():
    result = ledger(row())
    assert result == dict(status='FIT_SYNTHETIC', residual=207, fragments=2,
                          data_bytes=496, total_bytes=5660, amortized_bytes=566,
                          airtime_us=None)
    value = row()
    value['frame_airtime_us'] = 123
    assert ledger(value)['airtime_us'] == 2460


@pytest.mark.parametrize('field', ['cap', 'overhead', 'payload', 'fragment', 'startup',
                                   'renewal', 'messages', 'queue_bytes', 'journal_bytes'])
def test_unknown(field):
    value = row()
    value[field] = None
    assert ledger(value)['status'] == 'INSUFFICIENT'


@pytest.mark.parametrize('changes', [dict(overhead=255), dict(fragment=215),
                                     dict(queue_bytes=200), dict(journal_bytes=0)])
def test_no_fit(changes):
    value = row()
    value.update(changes)
    assert ledger(value)['status'] == 'NO_FIT'


@pytest.mark.parametrize('field,value', [('cap', -1), ('payload', True), ('messages', 0),
                                       ('overhead', '40'), ('startup', 0.5)])
def test_invalid(field, value):
    item = row()
    item[field] = value
    with pytest.raises(ValueError):
        ledger(item)


def test_cli(tmp_path, capsys, monkeypatch):
    path = tmp_path / 'row.json'
    path.write_text(json.dumps(row()))
    assert main([str(path)]) == 0
    assert json.loads(capsys.readouterr().out)['status'] == 'FIT_SYNTHETIC'
    path.write_text('{}')
    assert main([str(path)]) == 2
    assert 'invalid' in capsys.readouterr().err
    path.write_text('[')
    assert main([str(path)]) == 2
    path.unlink()
    assert main([str(path)]) == 2
    monkeypatch.setattr(sys, 'argv', ['feasibility.py', str(path)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module('feasibility', run_name='__main__')
    assert exc.value.code == 2
