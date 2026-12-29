"""Generator contract: deterministic byte-identical public artifacts."""
import runpy
import shutil

from test_doctor import ROOT


def test_generator(tmp_path):
    generator = tmp_path / 'build_fixtures.py'
    shutil.copyfile(ROOT / 'build_fixtures.py', generator)
    runpy.run_path(str(ROOT / 'build_fixtures.py'), run_name='__main__')
    runpy.run_path(str(generator), run_name='__main__')
    for relative in ['evidence-v1.schema.json', 'fixtures/symmetric.json', 'fixtures/negative.json', 'fixtures/invalid.json']:
        assert (tmp_path / relative).read_bytes() == (ROOT / relative).read_bytes()
