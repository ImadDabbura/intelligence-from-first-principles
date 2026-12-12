"""Check that future sources join the one Library without ID collisions or code changes."""
import copy
from pathlib import Path
import shutil
import tempfile
import unittest

from build_report import ROOT, build_shared, dump, load


class MultipleSources(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / 'collections', self.root / 'collections')
        shutil.copytree(ROOT / 'core', self.root / 'core')
        (self.root / 'scripts').mkdir()
        shutil.copy(ROOT / 'scripts/report-template.html', self.root / 'scripts/report-template.html')
        shutil.copy(ROOT / 'collections.json', self.root / 'collections.json')
        self.registry = load(self.root / 'collections.json')
        original = self.registry[0]
        screen = load(self.root / original['path'] / 'screening.json')['episodes']
        # Reuse a real high-priority entry under a second source: same local ID, different key.
        self.item = copy.deepcopy(next(e for e in screen if e['screening'].get('priority') == 'high' and e['screening'].get('in_library') is not False))
        self.item['published_at'] = '2030-01-02'  # Synthetic fixture, never published.
        self.id = self.item['id']
        fixture = self.root / 'collections/test-lectures'
        fixture.mkdir(parents=True)
        (fixture / 'episodes.json').write_text('[]\n')
        (fixture / 'sources.json').write_text('[]\n')
        (fixture / 'screening.json').write_text(dump({'episodes': [self.item]}))
        self.registry.append({'id': 'test-lectures', 'name': 'Test lecture series', 'short_name': 'Test',
                              'url': 'https://example.org/lectures', 'format': 'Lecture',
                              'path': 'collections/test-lectures', 'snapshot_date': '2030-01-03',
                              'coverage_note': 'Synthetic test fixture.'})
        (self.root / 'collections.json').write_text(dump(self.registry))

    def test_source_addition_shares_the_library(self):
        before = build_shared(ROOT)[1]
        links = load(self.root / 'core/links.json')
        links['test-lectures:' + self.id] = [{'id': 'L1', 'relation': 'EXTENSION'}]
        (self.root / 'core/links.json').write_text(dump(links))
        outputs, data = build_shared(self.root)
        self.assertEqual(len(data['backlog']), len(before['backlog']) + 1)
        self.assertEqual(data['summary']['inventory_range']['last'], '2030-01-02')
        copies = [b for b in data['backlog'] if b['key'].split(':', 1)[1] == self.id]
        self.assertEqual(len(copies), 2)
        self.assertEqual(len({b['key'] for b in copies}), 2)
        self.assertEqual(copies[-1]['format'], 'Lecture')
        self.assertEqual(copies[-1]['core'], [{'id': 'L1', 'relation': 'EXTENSION'}])
        self.assertEqual(data['collections'][0]['snapshot_date'], before['collections'][0]['snapshot_date'])
        self.assertEqual({p.suffix for p in outputs}, {'.html', '.json', '.md'})
        self.assertEqual(sum(p.suffix == '.html' for p in outputs), 1)
        sources = next(text for p, text in outputs.items() if p.name == 'SOURCES.md')
        self.assertIn('[Test lecture series](https://example.org/lectures) · Lecture', sources)
        self.assertIn('**In the Library:** 1 ·', sources)
        page = next(text for p, text in outputs.items() if p.suffix == '.html')
        self.assertNotIn('"episodes"', page)

    def test_item_left_out_after_full_reading_stays_out(self):
        before = build_shared(self.root)[1]
        self.item['screening'].update(in_library=False, library_note='Synthetic: left out after a full reading.')
        (self.root / 'collections/test-lectures/screening.json').write_text(dump({'episodes': [self.item]}))
        data = build_shared(self.root)[1]
        self.assertEqual(len(data['backlog']), len(before['backlog']) - 1)
        self.assertNotIn('test-lectures:' + self.id, {b['key'] for b in data['backlog']})
        # It is listed beside the Library with its reason and the core ideas recorded for it, and the page receives it.
        self.item['screening']['core_ideas'] = ['L1']
        (self.root / 'collections/test-lectures/screening.json').write_text(dump({'episodes': [self.item]}))
        outputs, data = build_shared(self.root)
        gone = next(i for i in data['left_out'] if i['key'] == 'test-lectures:' + self.id)
        self.assertEqual((gone['note'], gone['core']), ('Synthetic: left out after a full reading.', ['L1']))
        self.assertIn('"left_out"', next(text for p, text in outputs.items() if p.suffix == '.html'))
        self.item['screening']['core_ideas'] = ['L999']
        (self.root / 'collections/test-lectures/screening.json').write_text(dump({'episodes': [self.item]}))
        with self.assertRaisesRegex(AssertionError, 'unknown core id in core_ideas'):
            build_shared(self.root)
        self.item['screening']['core_ideas'] = []
        del self.item['screening']['library_note']
        (self.root / 'collections/test-lectures/screening.json').write_text(dump({'episodes': [self.item]}))
        with self.assertRaisesRegex(AssertionError, 'left out without a reason'):
            build_shared(self.root)

    def test_duplicate_source_is_rejected(self):
        self.registry.append(self.registry[0])
        (self.root / 'collections.json').write_text(dump(self.registry))
        with self.assertRaisesRegex(AssertionError, 'duplicate sources'):
            build_shared(self.root)

    def test_broken_core_link_is_rejected(self):
        links = load(self.root / 'core/links.json')
        links['missing:item'] = [{'id': 'L1', 'relation': 'EXTENSION'}]
        (self.root / 'core/links.json').write_text(dump(links))
        with self.assertRaisesRegex(AssertionError, 'not in the Library'):
            build_shared(self.root)

    def test_unknown_core_idea_is_rejected(self):
        links = load(self.root / 'core/links.json')
        key = next(iter(links))
        links[key] = [{'id': 'L999', 'relation': 'EXTENSION'}]
        (self.root / 'core/links.json').write_text(dump(links))
        with self.assertRaisesRegex(AssertionError, 'unknown core id'):
            build_shared(self.root)


if __name__ == '__main__':
    unittest.main()
