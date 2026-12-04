"""Render the four local bilingual volumes and index their weekly chapters."""
from collections import defaultdict
from html import escape
from itertools import groupby
import json
from pathlib import Path
import re

EDITION = Path(__file__).resolve().parent / 'editions' / 'ben-ish-chai'
YEARS = {
    0: ('Introduction and discourses', 'הקדמה ודרשות'),
    1: ('Halakhot · First year', 'הלכות · שנה ראשונה'),
    2: ('Halakhot · Second year', 'הלכות · שנה שנייה'),
}


def load():
    records = []
    for path in sorted(EDITION.glob('*/*.json')):
        record = json.loads(path.read_text(encoding='utf-8'))
        if path.parent.name != record['volume'] or path.stem != record['segments'][0][0].lower():
            raise ValueError(f'Ben Ish Chai section does not match path {path.name}')
        record['href'] = f'{path.parent.name}/{path.stem}/'
        records.append(record)
    if {r['volume'] for r in records} != {'01', '02', '03', '04'}:
        raise ValueError('The Ben Ish Chai collection requires all four volumes')
    return records


def bilingual(en, he):
    return f'<span class="l-en" lang="en" dir="ltr">{escape(en)}</span><span class="l-he" lang="he" dir="rtl">{escape(he)}</span>'


def text_markup(content):
    # The source supplies only bold and italic. All other markup is displayed literally.
    return re.sub(r'&lt;(/?[bi])&gt;', r'<\1>', escape(content))


def volume_label(volume):
    return bilingual(f'Volume {int(volume)}', f'כרך {int(volume)}')


def frame(root, title, body):
    return f'''<!doctype html>
<html lang="en" data-mode="en" dir="ltr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)} · Shiurim</title>
<link rel="stylesheet" href="{root}assets/site.css"><link rel="stylesheet" href="{root}assets/parashah.css">
<script defer src="{root}assets/site.js"></script></head><body>
<header class="site-header"><a class="wordmark" href="{root}"><span class="brand-mark" aria-hidden="true">ש</span>
<span>SHIURIM<small lang="he" dir="rtl">שיעורים</small></span></a><div class="language-controls" role="group" aria-label="Reading language">
<button data-mode-set="en" aria-pressed="true">EN</button><button data-mode-set="he" aria-pressed="false" lang="he">עב</button>
<button data-mode-set="parallel" aria-pressed="false">EN | עב</button></div></header>
<main class="pa-page bih-library" id="main">{body}</main></body></html>'''


def weekly_links(records):
    by_parashah = defaultdict(list)
    for record in records:
        entry = {key: record[key] for key in ('en', 'he', 'year', 'volume', 'href')}
        for slug in record['parashot']:
            by_parashah[slug].append(entry)
    return by_parashah


def contents(records):
    parts = ['<h1>' + bilingual('Ben Ish Chai · Halakha', 'בן איש חי · הלכה') + '</h1>',
             '<p class="pa-note">' + bilingual('Rabbi Yosef Chaim of Baghdad · Hebrew and English', 'רבי יוסף חיים מבגדאד · עברית ואנגלית') + '</p>',
             '<nav class="pa-page-nav" aria-label="Volumes">']
    parts.extend(f'<a href="#volume-{volume}">{volume_label(volume)}</a>' for volume in ('01', '02', '03', '04'))
    parts.append('</nav>')
    for volume, entries in groupby(records, key=lambda record: record['volume']):
        parts.append(f'<section id="volume-{volume}" class="bih-volume"><h2>{volume_label(volume)}</h2>')
        for year, chapters in groupby(entries, key=lambda record: record['year']):
            parts.append(f'<h3>{bilingual(*YEARS[year])}</h3><ul class="pa-sichos">')
            parts.extend(f'<li><a href="{record["href"]}">{bilingual(record["en"], record["he"])}</a></li>' for record in chapters)
            parts.append('</ul>')
        parts.append('</section>')
    return frame('../', 'Ben Ish Chai · Halakha', ''.join(parts))


def section(record, previous, following):
    volume = record['volume']
    title = bilingual(record['en'], record['he'])
    index = f'<a href="../../#volume-{volume}">{bilingual("Contents", "תוכן העניינים")}</a>'
    parts = [f'<nav class="pa-page-nav">{index}<span>{volume_label(volume)}</span></nav>',
             f'<h1>{title}</h1>', f'<p class="pa-note">{bilingual(*YEARS[record["year"]])}</p>',
             '<div class="bih-chapter-text">']
    for identifier, number, original, translation in record['segments']:
        parts.append(f'<article class="bih-segment" id="{identifier}"><a class="bih-anchor" href="#{identifier}" '
                     f'aria-label="Segment {number}, {identifier}">{escape(number)}</a>'
                     f'<div class="bih-pair"><div class="l-he" lang="he" dir="rtl">{text_markup(original)}</div>'
                     f'<div class="l-en" lang="en" dir="ltr">{text_markup(translation)}</div></div></article>')
    parts.append('</div><nav class="pa-page-nav bih-next" aria-label="Adjacent sections">')
    for other, en, he in ((previous, '← Previous section', 'המדור הקודם'), (following, 'Next section →', 'המדור הבא')):
        if other:
            parts.append(f'<a href="../../{other["href"]}">{bilingual(en, he)}</a>')
    parts.append('</nav>')
    return frame('../../../', f'{record["en"]} · Ben Ish Chai', ''.join(parts))


def build(site, records):
    root = Path(site) / 'ben-ish-chai'
    root.mkdir(exist_ok=True)
    (root / 'index.html').write_text(contents(records), encoding='utf-8')
    for i, record in enumerate(records):
        output = root / record['href']
        output.mkdir(parents=True, exist_ok=True)
        previous = records[i - 1] if i else None
        following = records[i + 1] if i + 1 < len(records) else None
        (output / 'index.html').write_text(section(record, previous, following), encoding='utf-8')
