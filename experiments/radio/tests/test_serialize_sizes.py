import runpy
import json
from serialize_sizes import sizes


def test_sizes(capsys):
    expected = dict(cashuB=694, cbor=516, crawB=521, secret_utf8=161, witness_utf8=147)
    assert sizes() == expected
    runpy.run_module('serialize_sizes', run_name='__main__')
    assert json.loads(capsys.readouterr().out) == expected
