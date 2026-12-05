"""Weekly Parashah aids: name resolution, sanitising and placement in lesson pages."""
import json
import shutil
import tempfile
import unittest
import subprocess
from pathlib import Path

from reader import ben_ish_chai_library, parashah_aids, parashah_panel

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "reader/parashah-aids/data"


def record(slug, en, he):
    return {"slug": slug, "en": en, "he": he, "book": "Genesis", "sichos": [{"title": "Sicha", "url": "https://www.chabad.org/x"}],
            "dailyzohar": "https://dailyzohar.com/parasha/x/", "zohar": None,
            "zohar_link": {"section": "Zohar, " + en, "he_section": "זהר, " + he, "url": "https://www.sefaria.org/Zohar"},
            "moharan": {"ref": "Likutei Moharan 1", "heRef": "ליקוטי מוהר״ן א", "score": 3, "complete": True,
                        "url": "https://www.sefaria.org/Likutei_Moharan.1", "versions": {"he": "H", "en": "E"},
                        "licenses": {"he": "Public Domain", "en": "CC-BY-NC"},
                        "sections": [{"n": 1, "he": ["אשרי תמימי דרך"], "en": ["Happy are those"]}]},
            "chumash": {"ref": "Genesis 1:1-2", "url": "https://www.sefaria.org/Genesis.1", "verses": [
                {"c": 1, "v": 1, "he": "בְּרֵאשִׁית", "en": "In the beginning"}],
                "rashi": {"1:1": [{"he": "<b>בראשית.</b>", "en": "<b>In the beginning.</b>"}]},
                "versions": {"he": "H", "en": "E", "rashi": "R"}, "licenses": {"he": "CC-BY-SA", "en": "CC-BY", "rashi": "CC-BY"}}}


class ParashahTests(unittest.TestCase):
    def test_clean_drops_footnotes_and_markers(self):
        html = 'a<sup class="footnote-marker">1</sup><i class="footnote">note</i> <b>b</b>&nbsp;<span class="mam-spi-samekh">{ס}</span>'
        self.assertEqual(parashah_aids.clean(html), "a <b>b</b>")

    def test_single_chapter_parashah_keeps_its_verses(self):
        verses = list(parashah_aids.walk_verses((32, 1), (32, 3), [["a"], ["b", "c"], []]))
        self.assertEqual([(c, v, len(x)) for c, v, x in verses], [(32, 1, 1), (32, 2, 2), (32, 3, 0)])

    def test_hebrew_names_resolve_including_spelling_variants_and_doubles(self):
        entries = {e["slug"]: e for e in parashah_aids.parashot()}
        resolve = lambda name: [e["slug"] for e in parashah_panel.resolve(name, entries)]
        self.assertEqual(resolve("וישב"), ["vayeshev"])
        self.assertEqual(resolve("בחוקותי"), ["bechukotai"])
        self.assertEqual(resolve("כי תבא"), ["ki-tavo"])
        self.assertEqual(resolve("פינחס"), ["pinchas"])
        self.assertEqual(resolve("ויקהל-פקודי"), ["vayakhel", "pekudei"])
        self.assertEqual(resolve("פסח"), [])

    def test_cache_is_complete_for_the_configured_sources(self):
        files = sorted(DATA.glob("*.json"))
        self.assertEqual(len(files), 54)
        sources = set(parashah_panel.CONFIG["sources"])
        for path in files:
            r = json.loads(path.read_text(encoding="utf-8"))
            if "chumash" in sources:
                self.assertTrue(r["chumash"]["verses"], path.name)
                self.assertLess(sum(map(len, r["chumash"]["rashi"].values())), 5 * len(r["chumash"]["verses"]), path.name)
            if "moharan" in sources:
                self.assertTrue(r["moharan"]["sections"], path.name)

    def test_local_commentaries_cover_all_portions_with_edition_attribution(self):
        if "commentaries" not in parashah_panel.CONFIG["sources"]:
            self.skipTest("commentaries are specific to Shiurim")
        allowed = {"Public Domain", "CC0", "CC-BY", "CC-BY-SA"}
        entries = parashah_panel.load()
        self.assertEqual(len(entries), 54)
        for portion in entries.values():
            readings = portion["commentaries"]
            names = {reading["en"] for reading in readings}
            self.assertTrue({"Ramban", "Abarbanel", "Ibn Ezra", "Or HaChaim", "Rabbenu Bachya", "Sforno"} <= names, portion["slug"])
            for reading in readings:
                self.assertTrue(reading["url"].startswith("https://www.sefaria.org/"))
                for edition in reading["versions"].values():
                    self.assertTrue(edition["title"] and edition["source"] and edition["text"])
                    self.assertIn(edition["license"], allowed)
        html = parashah_panel.mefarshim_page(entries["vayishlach"])
        self.assertIn('lang="he" dir="rtl"', html)
        self.assertIn("Ben Ish Chai · Second Year", html)

    def test_complete_mefarshim_are_stored_verse_by_verse_for_every_portion(self):
        if "commentaries" not in parashah_panel.CONFIG["sources"]:
            self.skipTest("commentaries are specific to Shiurim")
        allowed = {"Public Domain", "CC0", "CC-BY", "CC-BY-SA"}
        entries = parashah_panel.load()
        for portion in entries.values():
            works = portion["mefarshim"]
            self.assertEqual([w["key"] for w in works], list(parashah_panel.MEFARSHIM_ORDER), portion["slug"])
            for work in works:
                self.assertIn(work["versions"]["he"]["license"], allowed)
                for edition in work["versions"]["en"]:
                    self.assertTrue(edition["license"] in allowed or edition["license"] == "CC-BY-NC" and "Strickman" in edition["title"])
            verses = {(v["c"], v["v"]) for v in portion["chumash"]["verses"]}
            covered = {(c, v) for c, v in verses for w in works if str(v) in w["chapters"].get(str(c), {})}
            self.assertGreater(len(covered), len(verses) // 3, portion["slug"])
        html = parashah_panel.mefarshim_page(entries["noach"])
        for key in parashah_panel.MEFARSHIM_ORDER:
            self.assertIn(f'data-pa-mef="{key}"', html)
            self.assertIn(f'data-mef="{key}"', html)
        self.assertIn('id="noach-m-6-9"', html)
        self.assertIn("Hebrew only", html)  # Abarbanel has little English
        main = parashah_panel.parashah_page(entries["noach"])
        self.assertIn('href="mefarshim/"', main)
        markup, _, _ = parashah_panel.panel([entries["noach"]])
        self.assertIn('data-src="../../parashah/noach/mefarshim/"', markup)

    def test_hirsch_has_the_same_verses_as_the_chumash(self):
        editions = parashah_panel.load()
        supplements = set()
        references = set()
        for parashah in editions.values():
            translations = parashah["hirsch"]
            original = parashah["chumash"]["verses"]
            self.assertEqual([(c, v) for c, v, _ in translations], [(v["c"], v["v"]) for v in original])
            for c, v, source in translations:
                self.assertTrue(source[0])
                references.add((parashah["book"], c, v))
                if len(source) == 3:
                    self.assertEqual(parashah["book"], "Genesis")
                    self.assertTrue(source[2].startswith("https://talmud.de/"))
                    supplements.add((c, v))
        self.assertEqual(len(references), 5846)
        self.assertEqual(len(supplements), 36)
        self.assertIn("Von Anfang hat Gott den Himmel und die Erde erschaffen.", parashah_panel.hirsch_pane(editions["bereshit"]))

    def test_hirsch_commentary_is_in_the_matching_verse_disclosure(self):
        editions = parashah_panel.load()
        self.assertEqual(len(editions), 54)
        total = 0
        continuations = []
        for slug, portion in editions.items():
            groups = portion["hirsch-commentary"]
            verse_refs = {(c, v) for c, v, _ in portion["hirsch"]}
            self.assertTrue(groups, slug)
            for group in groups:
                total += 1
                first_page, last_page = group["pages"]
                self.assertLessEqual(first_page, last_page)
                self.assertTrue(group["paragraphs"])
                if group["at"] is None:
                    continuations.append(slug)
                else:
                    c, first, last = group["at"]
                    self.assertIn((c, first), verse_refs)
                    self.assertLessEqual(first, last)
        self.assertEqual(total, 3468)
        self.assertCountEqual(continuations, ["toldot", "vayetzei"])
        html = parashah_panel.hirsch_pane(editions["bereshit"])
        verse = html.split('id="hirsch-1-1"', 1)[1].split('id="hirsch-1-2"', 1)[0]
        self.assertIn('<details class="pa-rashi pa-hirsch-comment">', verse)
        self.assertIn("Die Lautverwandtschaft", verse)
        self.assertIn('<bdi lang="he" dir="rtl">', verse)
        self.assertIn("PDF-Seiten 9–14", verse)

    def test_ben_ish_chai_preserves_bands_and_segment_ids(self):
        records = ben_ish_chai_library.load()
        self.assertEqual(len(records), 154)
        self.assertEqual(sum(len(section["segments"]) for section in records), 2967)
        locations = {(section["volume"], segment[0]) for section in records for segment in section["segments"]}
        self.assertEqual(len(locations), 2967)
        self.assertTrue({("01", "BIH-0000519"), ("02", "BIH-0000519")} <= locations)
        weekly = ben_ish_chai_library.weekly_links(records)
        self.assertEqual(len(weekly), 54)
        self.assertIn("02/bih-0001030/", {record["href"] for record in weekly["vayechi"]})
        self.assertIn("04/bih-0002589/", {record["href"] for record in weekly["shlach"]})
        self.assertIn('<b>bold</b> &lt;script&gt;', ben_ish_chai_library.text_markup("<b>bold</b> <script>"))

    def test_weekly_ben_ish_chai_can_read_the_chapter_in_place(self):
        portion = parashah_panel.load()["vayishlach"]
        html = parashah_panel.ben_ish_chai_pane(portion)
        self.assertIn('data-pa-bih="../../ben-ish-chai/04/bih-0002077/"', html)
        self.assertIn('class="pa-bih-text"', html)
        record = next(r for r in ben_ish_chai_library.load() if r["href"] == "04/bih-0002077/")
        chapter = ben_ish_chai_library.section(record, None, None)
        self.assertIn('<div class="bih-chapter-text">', chapter)
        self.assertIn('id="BIH-0002077"', chapter)

    def test_lesson_gains_a_small_panel_and_the_parashah_page_holds_the_text(self):
        source = next(iter(sorted((ROOT / "site/shiur").glob("*/index.html"))))
        found = [record("bereshit", "Bereshit", "בראשית")]
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "index.html"
            shutil.copyfile(source, page)
            self.assertTrue(parashah_panel.enrich(page, found))
            self.assertFalse(parashah_panel.enrich(page, found))   # idempotent
            html = page.read_text()
            self.assertEqual(html.count('id="parashah-aids"'), 1)
            self.assertIn('data-src="../../parashah/bereshit/"', html)
            self.assertNotIn("In the beginning", html)
            self.assertNotIn("Happy are those", html)
        standalone = parashah_panel.parashah_page(found[0])
        self.assertIn("Content-Security-Policy", standalone)
        for key, _, _ in parashah_panel.TABS:
            self.assertIn(f'id="{key}" data-pane="{key}"', standalone)
        expected = {"chumash": 'lang="he" dir="rtl"><b>בראשית.</b>', "moharan": "Happy are those",
                    "zohar": "https://dailyzohar.com/parasha/x/", "sichos": "https://www.chabad.org/x",
                    "commentaries": 'id="commentaries"', "hirsch": "https://archive.org/details/derpentateuch01hirsuoft",
                    "ben-ish-chai": "../../ben-ish-chai/"}
        for key, _, _ in parashah_panel.TABS:
            self.assertIn(expected[key], standalone)


class LearnTests(unittest.TestCase):
    """Guided learning ("Begin learning") is an additional layer: it adds, it never replaces."""

    def setUp(self):
        if not parashah_panel.LEARN:
            self.skipTest("guided learning is switched off for this site")
        self.entries = parashah_panel.load()

    def test_aliyot_cover_every_portion_in_order(self):
        for slug, record in self.entries.items():
            verses = [(v["c"], v["v"]) for v in record["chumash"]["verses"]]
            aliyot = record["aliyot"]
            self.assertEqual(len(aliyot), 7, slug)
            self.assertEqual(tuple(aliyot[0][0]), verses[0], slug)
            self.assertEqual(tuple(aliyot[-1][1]), verses[-1], slug)
            positions = [verses.index(tuple(point)) for aliyah in aliyot for point in aliyah]
            self.assertEqual(positions, sorted(positions), slug)

    def test_parashah_page_offers_learning_without_touching_the_panes(self):
        record = self.entries["noach"]
        html = parashah_panel.parashah_page(record)
        self.assertIn('class="lh-start" data-lh-start="noach" data-lh-src="./" hidden', html)
        self.assertIn('assets/learn.js', html)
        data = json.loads(html.split('<script type="application/json" id="lh-data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(data["slug"], "noach")
        self.assertEqual(len(data["aliyot"]), 7)
        self.assertTrue(data["mefarshim"])
        for key, _, _ in parashah_panel.TABS:
            self.assertIn(f'data-pane="{key}"', html)
        markup, _, button = parashah_panel.panel([record])
        self.assertIn("data-lh-start", markup)
        self.assertIn("data-lh-start", button)
        self.assertIn('data-pa-open', button)

    def test_learning_scripts_are_valid_and_complete(self):
        assets = parashah_panel.AIDS / "assets"
        voices = (assets / "learn-voices.js").read_text(encoding="utf-8")
        for role in ("chavruta", "rav", "rosh", "chacham", "yoetz"):
            self.assertIn(f"{role}: {{ en:", voices)
        self.assertIn("שֶׁלֹּא יֶאֱרַע דְּבַר תַּקָּלָה", voices)
        self.assertIn("מוֹדֶה אֲנִי לְפָנֶיךָ", voices)
        node = shutil.which("node")
        if node:
            for name in ("learn.js", "learn-voices.js"):
                subprocess.run([node, "--check", str(assets / name)], check=True)


if __name__ == "__main__":
    unittest.main()
