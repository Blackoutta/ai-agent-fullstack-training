"""Student-distributed environment checks; no solutions or model calls needed."""
import json
from pathlib import Path
import tempfile
import unittest
from coursekit import core as c

class PackageTests(unittest.TestCase):
    def test_all_six_fixture_hashes(self):
        self.assertEqual(len(c.manifest()['sources']),6)
        self.assertTrue(c.doctor()['ready'])

    def test_passage_locations_are_exact(self):
        passages=c.read(c.ROOT/'fixtures/passages.json')
        sources={s['source_id']:s for s in c.manifest()['sources']}
        for sid,items in passages.items():
            lines=(c.ROOT/sources[sid]['path']).read_text(encoding='utf-8').splitlines()
            for item in items:
                start,end=[int(x[1:]) for x in item['locator'].split(':')[1].split('-')]
                self.assertEqual(item['excerpt'],'\n'.join(lines[start-1:end]))

    def test_internal_fixtures_are_declared_synthetic(self):
        for s in c.manifest()['sources']:
            self.assertEqual(s['synthetic'],s['kind']=='internal')

    def test_starter_skill_is_valid_json(self):
        self.assertIsInstance(c.policy()['dimensions'],list)

    def test_output_never_overwritten(self):
        with tempfile.TemporaryDirectory(prefix='course package ') as tmp:
            out=c.new_run(Path(tmp)/'new run')
            with self.assertRaises(ValueError):c.new_run(out)

    def test_no_provider_cost_is_fabricated(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=c.new_run(Path(tmp)/'run')
            u=c.read(out/'run.json')['usage']
            self.assertEqual(u['provider_calls'],0)
            self.assertIsNone(u['total_tokens'])

if __name__=='__main__':unittest.main()
