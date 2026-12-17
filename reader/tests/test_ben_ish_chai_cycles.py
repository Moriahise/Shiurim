"""Later reading cycles: same component as 5787, only within each cycle's dates, never twice."""
from hashlib import sha256
import json
from unittest.mock import patch
from reader import ben_ish_chai_library, parashah_aids, parashah_panel
from pathlib import Path
import tempfile
import unittest
from reader import ben_ish_chai as bic
from reader import ben_ish_chai_cycles as cyc
from reader.portraits import Document


class BenIshChaiCyclesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = json.loads((bic.ROOT/'site/data/catalogue.json').read_text())['editions']
        cls.template = (bic.ROOT/'site/shiur'/cls.catalogue[0]['id']/'index.html').read_text()

    @staticmethod
    def sample(year=5788, excluded=()):
        """Temporary fixtures only. Do not copy any existing editorial summary."""
        data = bic.load()
        dates = {5788: ('2027-10-30', '2028-10-14'), 5789: ('2028-10-14', '2029-10-06')}
        data.update(reading_cycle=year, cycle_start=dates[year][0], next_cycle_start=dates[year][1])
        chapters = {(r['year'], r['parashot'][0]): r for r in ben_ish_chai_library.load() if r['parashot']}
        used = set(excluded)
        for e, portion in zip(data['editions'], parashah_aids.parashot()):
            slug = portion['slug']
            r = chapters.get((2, slug)) if year == 5788 else None
            r = r or chapters[0, slug]
            sid, number, he, en = next(s for s in r['segments'] if s[0] not in used and s[2] and s[3])
            used.add(sid)
            raw = json.dumps({'he': he, 'en': en}, ensure_ascii=False, sort_keys=True)
            e['source'] = dict(year=r['year'], segment_id=sid, section=number, en=en, he=he,
                               chapter={k: r[k] for k in ('en', 'he')}, sha256=sha256(raw.encode()).hexdigest())
            e['title'] = e['essence'] = {'en': 'Test only', 'he': 'בדיקה בלבד'}
        return data

    def test_every_supplied_cycle_file_is_complete_and_unchanged_at_its_source(self):
        used = {e['source']['segment_id'] for e in bic.load()['editions']}
        for cycle in cyc.cycles():
            data = cyc.load(cycle)
            ids = {e['source']['segment_id'] for e in data['editions']}
            self.assertEqual(len(ids), 54, cycle)
            self.assertFalse(ids & used, f'{cycle} repeats a passage of an earlier cycle')
            used |= ids
            for entry in data['editions']:
                self.assertEqual(cyc.resolve(entry['parashah'], data), [entry])

    def test_cycles_follow_each_other_without_gap(self):
        years = cyc.cycles()
        starts = {bic.load()['reading_cycle']: bic.load()['next_cycle_start']}
        for cycle in years:
            data = cyc.load(cycle)
            if cycle - 1 in starts:
                self.assertEqual(data['cycle_start'], starts[cycle - 1], cycle)
            starts[cycle] = data['next_cycle_start']

    def _site(self, folder, fixtures):
        site = Path(folder); (site/'data').mkdir(); (site/'assets').mkdir()
        for eid, target, name in fixtures:
            page = site/'shiur'/eid/'index.html'; page.parent.mkdir(parents=True)
            page.write_text(self.template)
        (site/'data/catalogue.json').write_text(json.dumps({'editions': [
            {'id': e, 'target_shabbat': t, 'parashah': {'he': n}} for e, t, n in fixtures]}))
        return site

    def test_only_lessons_inside_a_later_cycle_receive_its_essence(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as data_dir:
            data_dir = Path(data_dir)
            (data_dir/'5788.json').write_text(json.dumps(self.sample(), ensure_ascii=False))
            site = self._site(folder, [('5787-old', '2026-10-10', 'בראשית'),
                                       ('5788-bereshit', '2027-10-30', 'בראשית'),
                                       ('5788-double', '2028-04-08', 'ויקהל, פקודי'),
                                       ('5789-later', '2028-10-14', 'בראשית')])
            before = {p: p.read_bytes() for p in site.rglob('*') if p.is_file()}
            result = cyc.apply(site, data_dir)
            self.assertEqual(result['updated_lessons'], {5788: ['5788-bereshit', '5788-double']})
            for p, raw in before.items():
                if p.parent.name not in ('5788-bereshit', '5788-double') and p.name != 'catalogue.json':
                    self.assertEqual(p.read_bytes(), raw, str(p))
            page = (site/'shiur/5788-double/index.html').read_text()
            doc = Document(page)
            self.assertEqual(sum(n.has('bic-study') for n in doc.nodes), 2)
            section = next(n for n in doc.nodes if bic.MARKER in n.attrs)
            self.assertEqual(section.attrs[bic.MARKER], '5788')
            self.assertEqual(section.end, next(n for n in doc.nodes if n.has('guiding-question')).start)
            self.assertEqual(cyc.apply(site, data_dir)['updated_lessons'], {5788: []})

    def test_the_label_names_the_work_of_the_cycle(self):
        data = self.sample(5789)
        markup = cyc.component(data['editions'][:1], data)
        self.assertIn('<strong>Discourses</strong>', markup)
        self.assertIn('<strong>דרשות</strong>', markup)
        self.assertIn(bic.MARKER + '="5789"', markup)

    def test_no_later_cycle_file_means_no_change(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as empty:
            site = self._site(folder, [('5788-bereshit', '2027-10-30', 'בראשית')])
            self.assertEqual(cyc.apply(site, Path(empty))['updated_lessons'], {})

    def test_a_changed_source_passage_is_rejected(self):
        with tempfile.TemporaryDirectory() as data_dir:
            data = self.sample()
            data['editions'][0]['source']['he'] += ' שינוי'
            (Path(data_dir)/'5788.json').write_text(json.dumps(data, ensure_ascii=False))
            with self.assertRaises(ValueError): cyc.load(5788, Path(data_dir))


    def test_calendar_boundary_and_two_annual_files(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            first = self.sample()
            second = self.sample(5789, {e['source']['segment_id'] for e in first['editions']})
            for data in (first, second):
                (folder / f"{data['reading_cycle']}.json").write_text(json.dumps(data))
            site = self._site(work, [('old','2027-10-23','וזאת הברכה'), ('festival','2028-04-15','פסח'),
                                     ('end','2028-10-12','וזאת הברכה'), ('new','2028-10-14','בראשית')])
            self.assertEqual(cyc.apply(site, folder)['updated_lessons'], {5788:['end'], 5789:['new']})
            self.assertIn('Discourses', (site/'shiur/end/index.html').read_text())
            self.assertIn('../../ben-ish-chai/', (site/'shiur/new/index.html').read_text())
            second['cycle_start'] = '2028-10-07'
            (folder/'5789.json').write_text(json.dumps(second))
            with self.assertRaises(ValueError):
                cyc.apply(site, folder)

    def test_local_edition_detects_recomputed_hash_and_wrong_source(self):
        data = self.sample()
        source = data['editions'][0]['source']
        source['en'] += ' changed'
        raw = json.dumps({k: source[k] for k in ('en', 'he')}, ensure_ascii=False, sort_keys=True)
        source['sha256'] = sha256(raw.encode()).hexdigest()
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'5788.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'changed bilingual segment'):
                cyc.load(5788, Path(folder))

    def test_other_works_require_edition_license_and_link(self):
        with tempfile.TemporaryDirectory() as folder:
            for work in ('aderet-eliyahu', 'rav-pealim'):
                data = self.sample(5789)
                data['work_id'] = work
                for e in data['editions']:
                    e['source'].pop('year')
                    e['source'].update(segment_id=work + '-' + str(e['number']),
                                       edition='Test', license='Fixture', url='https://example.org/source')
                path = Path(folder)/'5789.json'
                path.write_text(json.dumps(data))
                loaded = cyc.load(5789, Path(folder))
                html = cyc.component(loaded['editions'][:1], loaded)
                self.assertIn(cyc.OTHER_WORKS[work][1], html)
                self.assertIn('https://example.org/source', html)
                data['editions'][0]['source']['url'] = 'javascript:void(0)'
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    cyc.load(5789, Path(folder))

    def test_course_budget_excludes_regular_lessons_and_enforces_limit(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ('5788-halakha', '5788-01-bereshit-halacha', '5788-01-bereshit-halacha/sources',
                         '5788-holiday-sukkot-halacha', '5788-2027-10-23', '5787-01-bereshit-halacha'):
                directory = root/'shiur'/name
                directory.mkdir(parents=True)
                (directory/'index.html').write_bytes(b'123')
            self.assertEqual(parashah_panel.annual_course_bytes(root), 12)
            with patch.object(parashah_panel, 'ANNUAL_COURSE_BYTES', 12):
                with self.assertRaises(ValueError):
                    parashah_panel.annual_course_bytes(root)


if __name__ == '__main__': unittest.main()
