"""Add the weekly Parashah study panel to every Parashah lesson in the deployment copy.

Run last: python3 reader/parashah_panel.py --site _site

Each Parashah's material is written once to _site/parashah/<slug>/ (a complete page
that also works without JavaScript). Lesson pages of every reading cycle carry only a
small panel that loads the material of their Parashah from there, so three cycles do
not triple the size. The build reads the checked-in source caches.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import shutil
import sys
import unicodedata
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AIDS = ROOT / "reader/parashah-aids"
sys.path.insert(0, str(ROOT))
from reader import ben_ish_chai_library

try:
    from reader.portraits import MAX_READER_BYTES  # Shiurim's shared size limit
except ImportError:
    MAX_READER_BYTES = None
CONFIG = json.loads((AIDS / "config.json").read_text(encoding="utf-8"))

# Spellings used in lessons -> Sefaria's spelling (after normalize()).
ALIASES = {"בחוקותי": "בחוקתי", "בחקותי": "בחוקתי", "בחקתי": "בחוקתי", "כיתבא": "כיתבוא", "פינחס": "פנחס",
           "שלחלך": "שלח", "בהעלתך": "בהעלותך", "מצרע": "מצורע", "תצווה": "תצוה"}
HEBREW_DIGITS = [(400, "ת"), (300, "ש"), (200, "ר"), (100, "ק"), (90, "צ"), (80, "פ"), (70, "ע"), (60, "ס"), (50, "נ"),
                 (40, "מ"), (30, "ל"), (20, "כ"), (10, "י"), (9, "ט"), (8, "ח"), (7, "ז"), (6, "ו"), (5, "ה"), (4, "ד"),
                 (3, "ג"), (2, "ב"), (1, "א")]
TABS = [(t["key"], t["en"], t["he"]) for t in CONFIG["tabs"]]
TITLE, BUTTON = CONFIG["title"], CONFIG["button"]
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' ; "
       "font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'")
HIRSCH_VOLUMES = {"Genesis": 1, "Exodus": 2, "Leviticus": 3, "Numbers": 4, "Deuteronomy": 5}
HIRSCH_BOOKS = {"Genesis": "Genesis", "Exodus": "Exodus", "Leviticus": "Levitikus",
                "Numbers": "Numeri", "Deuteronomy": "Deuteronomium"}
HIRSCH_COMMENTARY_BYTES = 16_000_000
HEBREW_RUN = re.compile(r"[\u0590-\u05ff]+(?:[ '\u2018\u2019\u05be-]+[\u0590-\u05ff]+)*")


def bi(en, he, tag="span", cls=""):
    c = f"{cls} " if cls else ""
    return (f'<{tag} class="{c}l-en" lang="en" dir="ltr">{escape(en)}</{tag}>'
            f'<{tag} class="{c}l-he" lang="he" dir="rtl">{escape(he)}</{tag}>')


def raw(en_html, he_html, tag="p", cls=""):
    c = f"{cls} " if cls else ""
    out = ""
    if he_html:
        out += f'<{tag} class="{c}l-he" lang="he" dir="rtl">{he_html}</{tag}>'
    if en_html:
        out += f'<{tag} class="{c}l-en" lang="en" dir="ltr">{en_html}</{tag}>'
    return out


def gematria(n):
    out = ""
    while n:
        if n in (15, 16):
            return out + ("טו" if n == 15 else "טז")
        value, letter = next((v, l) for v, l in HEBREW_DIGITS if v <= n)
        out, n = out + letter, n - value
    return out


def normalize(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if c.isalpha() and not unicodedata.combining(c))
    return text[4:] if text.startswith("פרשת") else text


def load(ben_ish_chai_records=None):
    has_commentaries = "commentaries" in CONFIG["sources"]
    supplementary = {}
    if has_commentaries:
        for path in sorted((AIDS / "commentaries").glob("*.json")):
            supplementary.update(json.loads(path.read_text(encoding="utf-8")))
    hirsch = {}
    if "hirsch" in CONFIG["sources"]:
        for book in HIRSCH_VOLUMES:
            path = ROOT / "reader" / "editions" / "hirsch" / f"{book.lower()}.json"
            hirsch[book] = json.loads(path.read_text(encoding="utf-8"))
    ben_ish_chai = {}
    if "ben-ish-chai" in CONFIG["sources"]:
        records = ben_ish_chai_library.load() if ben_ish_chai_records is None else ben_ish_chai_records
        ben_ish_chai = ben_ish_chai_library.weekly_links(records)
    entries = {}
    for path in sorted((AIDS / "data").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if has_commentaries:
            record["commentaries"] = supplementary[record["slug"]]
        if hirsch:
            book = hirsch[record["book"]]
            record["hirsch"] = [(v["c"], v["v"], book[f'{v["c"]}:{v["v"]}']) for v in record["chumash"]["verses"]]
            location = ROOT / "reader" / "editions" / "hirsch" / "commentary" / f'{record["slug"]}.json.gz'
            with gzip.open(location, "rt", encoding="utf-8") as file:
                record["hirsch-commentary"] = json.load(file)
        if ben_ish_chai:
            record["ben-ish-chai"] = ben_ish_chai[record["slug"]]
        entries[record["slug"]] = record
    return entries


def resolve(hebrew, entries):
    """Map a lesson's Hebrew Parashah name (single or doubled) to cached Parashot."""
    name = normalize(hebrew)
    for alias, canonical in ALIASES.items():
        name = name.replace(alias, canonical)
    by_name = sorted(((normalize(e["he"]), e) for e in entries.values()), key=lambda x: -len(x[0]))
    found = []
    while name:
        match = next(((n, e) for n, e in by_name if name.startswith(n)), None)
        if not match:
            return []
        found.append(match[1])
        name = name[len(match[0]):]
    return found if len(found) <= 2 else []


# ---------------------------------------------------------------- shared Parashah page
def chumash_pane(r):
    c = r["chumash"]
    out, chapter = [], None
    for verse in c["verses"]:
        if verse["c"] != chapter:
            chapter = verse["c"]
            out.append('<h4 class="pa-chapter">' + bi(f"Chapter {chapter}", f"פרק {gematria(chapter)}") + "</h4>")
        key = f"{verse['c']}:{verse['v']}"
        comments = c["rashi"].get(key, [])
        rashi = ""
        if comments:
            rashi = ('<details class="pa-rashi"><summary>' + bi("Rashi", "רש״י") + f' <span class="pa-count">{len(comments)}</span></summary>'
                     + "".join('<div class="pa-rc">' + raw(x["en"], x["he"]) + "</div>" for x in comments) + "</details>")
        out.append(f'<div class="pa-verse" id="{r["slug"]}-v-{verse["c"]}-{verse["v"]}">'
                   f'<span class="pa-vn">{bi(key, gematria(verse["c"]) + ":" + gematria(verse["v"]))}</span>'
                   f'<div class="pa-vt">{raw(verse["en"], verse["he"])}{rashi}</div></div>')
    credit = (f'Hebrew: {c["versions"]["he"]} ({c["licenses"]["he"]}) · English: {c["versions"]["en"]} ({c["licenses"]["en"]}) · '
              f'Rashi: {c["versions"]["rashi"]} ({c["licenses"]["rashi"]}) · via Sefaria')
    return ('<div class="pa-tools"><button type="button" data-pa-rashi hidden>' + bi("Open all Rashi", "פתח את כל רש״י") + "</button>"
            f'<a href="{escape(c["url"], quote=True)}" rel="noopener" target="_blank">Sefaria ↗</a></div>'
            + "".join(out) + f'<p class="pa-credit">{escape(credit)}</p>')


def zohar_pane(r):
    z, link = r.get("zohar"), r.get("zohar_link")
    links = ""
    if r.get("dailyzohar"):
        links += (f'<a class="pa-card" href="{escape(r["dailyzohar"], quote=True)}" rel="noopener" target="_blank">'
                  + bi("DailyZohar · " + r["en"], "DailyZohar · " + r["he"], "span", "pa-card-title")
                  + bi("Commentary by Zion Nefesh on the Zohar of this Parashah, based on the Sulam. Opens DailyZohar.com.",
                       "פירוש של ציון נפש על זוהר הפרשה, על פי הסולם. נפתח באתר DailyZohar.com.", "span", "pa-card-text") + "</a>")
    if link:
        links += (f'<a class="pa-card" href="{escape(link["url"], quote=True)}" rel="noopener" target="_blank">'
                  + bi(link["section"] + " · Sefaria", link["he_section"] + " · ספריא", "span", "pa-card-title")
                  + bi("The whole Zohar section on this Parashah: Aramaic, Hebrew translation and the Soncino English, paragraph by paragraph.",
                       "כל מדור הזוהר לפרשה: ארמית, תרגום עברי והתרגום האנגלי של סונצינו, פסקה אחר פסקה.", "span", "pa-card-text") + "</a>")
    if not z:
        if not links:
            return '<p class="pa-note">' + bi("The Zohar has no section of its own for this Parashah.", "לפרשה זו אין בזהר מדור משלה.") + "</p>"
        return (f'<div class="pa-cards">{links}</div>'
                + '<p class="pa-credit">' + bi("DailyZohar.com does not permit republishing; its commentary is therefore linked, not copied.",
                                               "DailyZohar.com אינו מתיר פרסום חוזר; לכן הפירוש מקושר ואינו מועתק.") + "</p>")
    paras = []
    for p in z["paragraphs"]:
        if not (p["ar"] or p["en"]):
            continue
        paras.append(f'<div class="pa-zp" id="{r["slug"]}-z-{p["ref"].replace(":", "-")}"><span class="pa-vn">{escape(p["ref"])}</span><div class="pa-vt">'
                     + (f'<p class="pa-ar l-he" lang="arc" dir="rtl">{p["ar"]}</p>' if p["ar"] else "")
                     + raw(p["en"], p["he"]) + "</div></div>")
    more = "" if z["complete"] else ('<p class="pa-more"><a href="' + escape(z["url"], quote=True) + '" rel="noopener" target="_blank">'
                                     + bi("Continue the Zohar on this Parashah on Sefaria ↗", "להמשך הזהר על הפרשה בספריא ↗") + "</a></p>")
    credit = (f'Aramaic: {z["versions"]["ar"]} · Hebrew: {z["versions"]["he"]} · English: {z["versions"]["en"]} (Public Domain) · via Sefaria')
    return ('<div class="pa-tools"><button type="button" data-pa-aramaic aria-pressed="true" hidden>' + bi("Aramaic", "ארמית") + "</button>"
            + "</div>"
            + '<p class="pa-ref">' + bi(z["ref"], z["he_section"]) + "</p>"
            + "".join(paras) + more + f'<div class="pa-cards">{links}</div><p class="pa-credit">{escape(credit)}</p>')


def moharan_pane(r, title):
    m = r["moharan"]
    if not m:
        return '<p class="pa-note">' + bi("No lesson of Likutei Moharan cites this Parashah directly.", "אין תורה בליקוטי מוהר״ן המצטטת פרשה זו במישרין.") + "</p>"
    sections = []
    for s in m["sections"]:
        rows = []
        for i in range(max(len(s["he"]), len(s["en"]))):
            rows.append(raw(s["en"][i] if i < len(s["en"]) else "", s["he"][i] if i < len(s["he"]) else ""))
        sections.append(f'<div class="pa-ms"><span class="pa-vn">§{s["n"]}</span><div class="pa-vt">{"".join(rows)}</div></div>')
    if m["score"] >= 0:
        why = bi(f"Chosen because it cites {m['score']} references from {title[0]} (via Sefaria's links).",
                 f"נבחרה משום שהיא מצטטת {m['score']} מקומות מפרשת {title[1]} (לפי קישורי ספריא).")
    else:
        why = bi(f"No lesson cites {title[0]} directly; this one cites its book most often ({-m['score']} references, via Sefaria's links).",
                 f"אין תורה המצטטת את פרשת {title[1]} במישרין; זו מצטטת את החומש שלה ביותר ({-m['score']} מקומות, לפי קישורי ספריא).")
    more = "" if m["complete"] else ('<p class="pa-more"><a href="' + escape(m["url"], quote=True) + '" rel="noopener" target="_blank">'
                                     + bi("Continue this lesson on Sefaria ↗", "להמשך התורה בספריא ↗") + "</a></p>")
    credit = f'Hebrew: {m["versions"]["he"]} ({m["licenses"]["he"]}) · English: {m["versions"]["en"]} ({m["licenses"]["en"]}) · via Sefaria'
    return (f'<div class="pa-tools"><a href="{escape(m["url"], quote=True)}" rel="noopener" target="_blank">Sefaria ↗</a></div>'
            + '<p class="pa-ref">' + bi(m["ref"], m["heRef"] or m["ref"]) + "</p>"
            + f'<p class="pa-why">{why}</p>' + "".join(sections) + more + f'<p class="pa-credit">{escape(credit)}</p>')


def sichos_pane(r):
    items = "".join(f'<li><a href="{escape(s["url"], quote=True)}" rel="noopener" target="_blank">{escape(s["title"])} ↗</a></li>' for s in r["sichos"])
    if not items:
        return '<p class="pa-note">' + bi("No selected sicha on this Parashah yet.", "עדיין אין שיחה נבחרת לפרשה זו.") + "</p>"
    return ('<p class="pa-note">' + bi("Selections from Likkutei Sichos: an English translation beside the original Hebrew or Yiddish, published by Sichos in English on Chabad.org.",
                                       "מבחר מלקוטי שיחות: תרגום לאנגלית לצד המקור בעברית או ביידיש, בהוצאת Sichos in English באתר Chabad.org.") + "</p>"
            + f'<ul class="pa-sichos" lang="en" dir="ltr">{items}</ul>'
            + '<p class="pa-credit">Links only · © Chabad.org / Sichos in English · <a href="https://www.chabad.org/therebbe/article_cdo/aid/6444732/jewish/Selections-From-Likkutei-Sichos.htm" rel="noopener" target="_blank">all selections ↗</a></p>')


def commentaries_pane(record):
    cards = []
    for reading in record.get("commentaries", []):
        editions = reading["versions"]
        if "en" in editions:
            body = raw(editions["en"]["text"], editions["he"]["text"], cls="pa-comment-text")
        else:
            body = f'<p class="pa-comment-text" lang="he" dir="rtl">{editions["he"]["text"]}</p>'
        credits = []
        for language, edition in editions.items():
            license_note = escape(edition["license"])
            source = escape(edition["source"], quote=True)
            credits.append(
                f'{language.upper()} · <a href="{source}" rel="noopener">{escape(edition["title"])}</a>'
                f' ({license_note})'
            )
        reference = f'<a href="{escape(reading["url"], quote=True)}" rel="noopener">{escape(reading["ref"])} ↗</a>'
        label = bi(reading["en"], reading["he"])
        if reading["kind"] == "halakhah":
            label += bi("Related halakhah", "הלכה קשורה", cls="pa-comment-kind")
        cards.append(
            f'<details class="pa-comment"><summary>{label}</summary><div class="pa-comment-body">'
            f'<p class="pa-ref">{reference}</p>{body}<p class="pa-credit">{" · ".join(credits)} · Sefaria</p>'
            '</div></details>'
        )
    return "".join(cards)


def hirsch_commentary_body(groups):
    out = []
    for group in groups:
        pages = group["pages"]
        reference = f"PDF-Seite {pages[0]}" if pages[0] == pages[1] else f"PDF-Seiten {pages[0]}–{pages[1]}"
        paragraphs = []
        for paragraph in group["paragraphs"]:
            pieces = []
            pos = 0
            for match in HEBREW_RUN.finditer(paragraph):
                pieces.append(escape(paragraph[pos:match.start()]))
                pieces.append(f'<bdi lang="he" dir="rtl">{escape(match[0])}</bdi>')
                pos = match.end()
            pieces.append(escape(paragraph[pos:]))
            paragraphs.append(f'<p>{"".join(pieces)}</p>')
        out.append(f'<div class="pa-rc">{"".join(paragraphs)}<p class="pa-verse-credit">{reference}</p></div>')
    return "".join(out)


def hirsch_pane(record):
    book = record["book"]
    volume = HIRSCH_VOLUMES[book]
    hirsch_url = f"https://archive.org/details/derpentateuch{volume:02d}hirsuoft"
    parts = ['<div lang="de" dir="ltr"><h3 class="pa-edition-title">Samson Raphael Hirsch</h3>',
             f'<p class="pa-note">Der Pentateuch · {HIRSCH_BOOKS[book]} · Deutsche Übersetzung</p>']
    if record.get("hirsch-commentary"):
        parts.append('<div class="pa-tools"><button type="button" data-pa-rashi hidden>Alle Hirsch-Kommentare öffnen</button></div>')
    if record["slug"] == "bereshit":
        parts.append('<details class="pa-comment"><summary>Aus dem Vorwort</summary><div class="pa-comment-body">'
                     '<blockquote>Den biblischen Text aus sich selber zu erklären; diese Erklärung aus dem '
                     'Wortausdruck in allen seinen Nuancen zu schöpfen</blockquote>'
                     '<p class="pa-note">Frankfurt am Main 1867</p></div></details>')
    annotations = {}
    continuations = []
    for group in record.get("hirsch-commentary", []):
        if group["at"] is None:
            continuations.append(group)
        else:
            c, first, last = group["at"]
            annotations.setdefault((c, first), []).append(group)
    if any(len(source) == 3 for _, _, source in record.get("hirsch", [])):
        parts.append('<p class="pa-note">Bei den ergänzten Versen ist in der gelieferten Vorlage nur der hebräische Toratext abgedruckt. '
                     'Dort fehlt auch der deutsche Kommentar.</p>')
    chapter = None
    for c, v, source in record.get("hirsch", []):
        if c != chapter:
            chapter = c
            parts.append(f'<h4 class="pa-chapter">Kapitel {c}</h4>')
        translation, page, *supplement = source
        anchor = f'hirsch-{c}-{v}'
        if supplement:
            credit = f'<a class="pa-verse-credit" href="{escape(supplement[0], quote=True)}" rel="noopener">Ergänzter Vers · Quelle ↗</a>'
        else:
            credit = f'<span class="pa-verse-credit">PDF-Seite {page}</span>'
        note = ""
        if related := annotations.get((c, v)):
            last = max(group["at"][2] for group in related)
            label = f"Hirsch · Verse {v}–{last}" if last > v else "Hirsch · Kommentar"
            note = f'<details class="pa-rashi pa-hirsch-comment"><summary>{label}</summary>{hirsch_commentary_body(related)}</details>'
        parts.append(f'<div class="pa-verse pa-hirsch-verse" id="{anchor}">'
                     f'<a class="pa-vn" href="#{anchor}">{c}:{v}</a>'
                     f'<div><p>{escape(translation)}</p>{credit}{note}</div></div>')
    if continuations:
        parts.append(f'<details class="pa-rashi pa-hirsch-comment"><summary>Kommentarfortsetzungen aus der Vorlage</summary>'
                     f'{hirsch_commentary_body(continuations)}</details>')
    parts.append(f'<p class="pa-credit">Textvorlage mit dem Titelblattvermerk Zadoq Ben Aahron. '
                 f'<a href="{hirsch_url}" rel="noopener">Historischer Band mit Erläuterungen ↗</a></p></div>')
    return "".join(parts)


def ben_ish_chai_pane(record):
    root = "../../ben-ish-chai/"
    groups = []
    primary = next((row for row in record.get("ben-ish-chai", []) if row["year"] == 1), None)
    for year, label in ben_ish_chai_library.YEARS.items():
        sections = [row for row in record.get("ben-ish-chai", []) if row["year"] == year]
        if not sections:
            continue
        links = "".join(
            f'<details class="pa-comment pa-bih" data-pa-bih="{root}{row["href"]}"{" open" if row is primary else ""}>'
            f'<summary>{bi(row["en"], row["he"])}</summary><div class="pa-comment-body">'
            '<div class="pa-bih-text"></div>'
            f'<p class="pa-verse-credit"><a href="{root}{row["href"]}">'
            f'{bi("Open full reading page ↗", "לעמוד הקריאה המלא ↗")}</a> · '
            f'{ben_ish_chai_library.volume_label(row["volume"])}</p></div></details>'
            for row in sections
        )
        groups.append(f'<h3 class="pa-chapter">{bi(*label)}</h3>{links}')
    catalogue = f'<p class="pa-more"><a href="{root}">{bi("Browse all four volumes →", "לכל ארבעת הכרכים ←")}</a></p>'
    return "".join(groups) + catalogue


def panes(r):
    makers = {"chumash": lambda: chumash_pane(r), "zohar": lambda: zohar_pane(r),
              "moharan": lambda: moharan_pane(r, (r["en"], r["he"])), "sichos": lambda: sichos_pane(r),
              "commentaries": lambda: commentaries_pane(r), "hirsch": lambda: hirsch_pane(r),
              "ben-ish-chai": lambda: ben_ish_chai_pane(r)}
    return {key: makers[key]() for key, _, _ in TABS}


def parashah_page(r):
    bodies = panes(r)
    sections = "".join(
        f'<section class="pa-pane" id="{key}" data-pane="{key}" data-slug="{r["slug"]}"><h2 class="pa-pane-title">{bi(en, he)}</h2>{bodies[key]}</section>'
        for key, en, he in TABS)
    nav = "".join(f'<a href="#{k}">{bi(en, he)}</a>' for k, en, he in TABS)
    return (f'<!doctype html>\n<html lang="en" dir="ltr" class="no-js" data-mode="en"><head>\n<meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(r["en"])} · Study aids · Shiurim</title>'
            f'<meta name="theme-color" content="#152d39"><meta name="color-scheme" content="light">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
            f'<link rel="icon" href="../../assets/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="../../assets/site.css">'
            f'<link rel="stylesheet" href="../../assets/parashah.css"><script defer src="../../assets/site.js"></script>'
            f'<script defer src="../../assets/parashah.js"></script></head><body class="pa-standalone">'
            f'<header class="site-header"><a class="wordmark" href="../../"><span class="brand-mark" aria-hidden="true">ש</span><span>SHIURIM<small lang="he" dir="rtl">שיעורים</small></span></a>'
            f'<div class="language-controls" role="group" aria-label="Reading language"><button data-mode-set="en" aria-pressed="true">EN</button>'
            f'<button data-mode-set="he" aria-pressed="false" lang="he">עב</button><button data-mode-set="parallel" aria-pressed="false">EN | עב</button></div></header>'
            f'<main id="main" class="pa-page"><p class="eyebrow">{bi(TITLE["en"] + " · study aids", TITLE["he"] + " · עזרי לימוד")}</p>'
            f'<h1>{bi(r["en"], r["he"])}</h1><nav class="pa-page-nav">{nav}</nav>{sections}</main></body></html>\n')


# ---------------------------------------------------------------- lesson pages
def panel(found):
    multi = len(found) > 1
    switch = ""
    if multi:
        switch = '<div class="pa-switch" role="group">' + "".join(
            f'<button type="button" data-pa-slug="{e["slug"]}" aria-pressed="{str(i == 0).lower()}">{bi(e["en"], e["he"])}</button>'
            for i, e in enumerate(found)) + "</div>"
    tabs = "".join(f'<a class="pa-tab" role="tab" href="#pa-{k}" data-pa-tab="{k}" aria-selected="false">{bi(en, he)}</a>' for k, en, he in TABS)
    body = ""
    for i, e in enumerate(found):
        for k, en, he in TABS:
            body += (f'<section class="pa-pane" data-pane="{k}" data-slug="{e["slug"]}" id="{"pa-" + k if i == 0 else "pa-" + k + "-" + e["slug"]}"'
                     f' data-src="../../parashah/{e["slug"]}/">'
                     f'<p class="pa-fallback"><a href="../../parashah/{e["slug"]}/#{k}">{bi("Open " + en + " for " + e["en"] + " →", "לפתיחת " + he + " ל" + e["he"] + " ←")}</a></p></section>')
    names_en = " · ".join(e["en"] for e in found)
    names_he = " · ".join(e["he"] for e in found)
    markup = (f'<section class="pa" id="parashah-aids" aria-labelledby="pa-heading" data-pa="{" ".join(e["slug"] for e in found)}"'
              f' data-label-en="{escape(BUTTON["en"], quote=True)}" data-label-he="{escape(BUTTON["he"], quote=True)}">'
              f'<header class="pa-head"><p class="eyebrow">{bi(TITLE["en"], TITLE["he"])}</p>'
              f'<h2 id="pa-heading">{bi(names_en + " · study aids", names_he + " · עזרי לימוד")}</h2>'
              f'<div class="pa-controls"><button type="button" data-pa-pin aria-pressed="false" hidden title="Pin beside the text · הצמדה לצד הטקסט">{bi("Pin", "הצמד")}</button>'
              f'<button type="button" data-pa-close hidden aria-label="Close · סגירה">×</button></div>{switch}'
              f'<nav class="pa-tabs" role="tablist" aria-label="Study aids">{tabs}</nav></header>'
              f'<div class="pa-body">{body}</div></section>')
    toc = (f'<p class="eyebrow pa-toc-head">{bi(TITLE["en"], TITLE["he"])}</p>'
           + "".join(f'<a class="pa-toc" href="#pa-{k}" data-pa-tab="{k}">{bi(en, he)}</a>' for k, en, he in TABS))
    button = f'<a class="pa-open" href="#parashah-aids" data-pa-open>{bi(BUTTON["en"], BUTTON["he"])}</a>'
    return markup, toc, button


def enrich(page, found):
    html = page.read_text()
    if 'id="parashah-aids"' in html:
        return False
    for needle in ("</head>", '<div class="reading-actions">', '<aside class="contents">', "</main>"):
        if html.count(needle) != 1:
            raise ValueError(f"Cannot place study aids in {page}: {needle}")
    markup, toc, button = panel(found)
    html = html.replace("</head>", '<link rel="stylesheet" href="../../assets/parashah.css"><script defer src="../../assets/parashah.js"></script></head>')
    html = html.replace('<div class="reading-actions">', '<div class="reading-actions">' + button)
    start = html.index('<aside class="contents">')
    end = html.index("</aside>", start)
    html = html[:end] + toc + html[end:]
    html = html.replace("</main>", markup + "</main>")
    page.write_text(html)
    return True


def build(site):
    site = Path(site)
    ben_ish_chai_records = ben_ish_chai_library.load() if "ben-ish-chai" in CONFIG["sources"] else None
    entries = load(ben_ish_chai_records)
    if not entries:
        print("No cached Parashah aids; nothing to add.")
        return 0
    for name in ("parashah.css", "parashah.js"):
        shutil.copyfile(AIDS / "assets" / name, site / "assets" / name)
    if ben_ish_chai_records:
        ben_ish_chai_library.build(site, ben_ish_chai_records)
    hirsch_bytes = 0
    for r in entries.values():
        out = site / "parashah" / r["slug"]
        out.mkdir(parents=True, exist_ok=True)
        page = parashah_page(r)
        if r.get("hirsch-commentary"):
            baseline = parashah_page({**r, "hirsch-commentary": []})
            hirsch_bytes += len(page.encode()) - len(baseline.encode())
        (out / "index.html").write_text(page, encoding="utf-8")
    catalogue = json.loads((site / "data/catalogue.json").read_text())
    enriched, skipped = 0, []
    for edition in catalogue["editions"]:
        page = site / "shiur" / edition["id"] / "index.html"
        if not page.exists():
            continue
        found = resolve(edition["parashah"]["he"], entries)
        if not found:
            skipped.append(edition["id"])
            continue
        enriched += enrich(page, found)
    total = sum(p.stat().st_size for p in site.rglob("*") if p.is_file())
    if hirsch_bytes >= HIRSCH_COMMENTARY_BYTES:
        raise ValueError(f"Hirsch commentary size limit exceeded: {hirsch_bytes} bytes")
    if MAX_READER_BYTES and total - hirsch_bytes >= MAX_READER_BYTES:
        raise ValueError(f"Reader size limit exceeded: {total} bytes")
    print(json.dumps({"parashot": len(entries), "lessons": enriched, "skipped": skipped, "bytes": total,
                      "hirsch_commentary_bytes": hirsch_bytes}))
    return enriched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    build(parser.parse_args().site)


if __name__ == "__main__":
    main()
