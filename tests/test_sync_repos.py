import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('sync', Path(__file__).parents[1] / 'tools/sync_repos.py')
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def repo(name='board', **kwargs):
    return dict(name=name, private=False, archived=False, fork=False,
                owner={'login': 'maker'}, created_at='2025-01-01T00:00:00Z',
                pushed_at='2026-01-01T00:00:00Z', description='A board', **kwargs)


class GeneratorTests(unittest.TestCase):
    def test_private_foreign_archived_forks_and_exclusions_never_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rows = [repo(), repo('maker.github.io'), repo('excluded')]
            for field, val in [('private', True), ('archived', True), ('fork', True), ('is_template', True), ('owner', {'login':'someone-else'})]:
                row = repo(field); row[field] = val; rows.append(row)
            (root/'project-selection.json').write_text(json.dumps({'include': [r['name'] for r in rows], 'exclude': ['excluded']}))
            rows.append(repo('unknown-future-project'))
            self.assertEqual(sync.generate(rows, 'maker', root), 1)
            self.assertEqual(len(list((root/'_posts').glob('*.md'))), 1)

    def test_missing_selection_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(sync.generate([repo()], 'maker', root), 0)
            self.assertEqual(json.loads((root/'_data/project_selection.json').read_text()), {'include': []})

    def test_stale_generated_pages_removed_and_authored_pages_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'project-selection.json').write_text(json.dumps({'include': ['BOARD']}))
            sync.generate([repo()], 'maker', root)
            manual = root/'_posts/2025-01-02-notes.md'
            manual.write_text('---\ntitle: Notes\n---\nMy notes')
            sync.generate([], 'maker', root)
            self.assertEqual(list((root/'_posts').glob('*.md')), [manual])

    def test_metadata_is_text_and_manual_collision_fails_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'project-selection.json').write_text(json.dumps({'include': ['board']}))
            row = repo(); row['description'] = '<script>bad()</script>{{site.secret}}'
            sync.generate([row], 'maker', root)
            page = next((root/'_posts').glob('*.md'))
            text = page.read_text()
            self.assertNotIn('<script>', text)
            self.assertNotIn('{{', text)
            page.write_text('---\ntitle: Personal notes\n---\nKeep this')
            with self.assertRaises(ValueError):
                sync.generate([row], 'maker', root)
            self.assertIn('Keep this', page.read_text())


if __name__ == '__main__':
    unittest.main()
