import json
from credit import main, Model


def test_cli_bounds(tmp_path):
    p = tmp_path / 'input'
    p.write_text(' ' * 65537)
    assert main([str(p)]) == 2
    p.write_text(json.dumps({'tariff': 'logical', 'events': [], 'extra': 1}))
    assert main([str(p)]) == 2
    p.write_text(json.dumps({'tariff': 'logical', 'events': [['local']] * 257}))
    assert main([str(p)]) == 2


def test_ambiguous_checkpoint_and_partial_release():
    m = Model('attempt')
    m.purchase('p', 'alice', 10)
    m.admit('f', 'alice', 32, 3, 0)
    m.tx('f', 1)
    checkpoint = m.snapshot()
    m = Model.restore(checkpoint)
    assert m.report()['reserved'] == 4
    m.finish('f', True)
    assert m.report()['credit'] == 8
    assert m.report()['reserved'] == 0
    assert m.report()['outstanding'] == 10
    m.settle('p', False)
    assert m.report()['outstanding'] == 10
    m.settle('p', True)
    assert m.report()['outstanding'] == 0
