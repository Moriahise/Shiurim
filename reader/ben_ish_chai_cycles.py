"""Add the Ben Ish Chai essence of every later reading cycle (5788 onwards) to the deployment copy.

Companion to ben_ish_chai.py, which keeps handling 5787 unchanged. For each file
reader/ben-ish-chai/<cycle>.json with cycle > 5787, every released Parashah lesson whose Shabbat falls
in that cycle receives the same highlighted component immediately before `.guiding-question`
(same markup, same stylesheet, same marker attribute with the cycle as value). The label names the
work for each passage. Files that do not exist yet change
nothing; lessons outside a cycle's dates, source sheets and all other pages stay untouched.
"""
from __future__ import annotations

import argparse
from datetime import date
from functools import lru_cache
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reader import ben_ish_chai as first, ben_ish_chai_library
from reader.ben_ish_chai import MARKER, STYLESHEET, normalize, pair
from reader.portraits import Document

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'reader/ben-ish-chai'
FIRST_CYCLE = 5787          # handled by ben_ish_chai.py
LABELS = {
    1: ({'en': 'Shana Rishona', 'strong': 'First Year'}, 'שנה ראשונה'),
    2: ({'en': 'Shana Sheniya', 'strong': 'Second Year'}, 'שנה שנייה'),
    0: ({'en': 'Derashot', 'strong': 'Discourses'}, 'דרשות'),
}
SECTION = {0: ({'en': 'Discourse ', 'he': 'דרוש '}), 1: ({'en': '§', 'he': 'סעיף '}), 2: ({'en': '§', 'he': 'סעיף '})}


# Separate works have their own identifiers and citation conventions.
OTHER_WORKS = {
    'aderet-eliyahu': ({'en': 'Aderet Eliyahu', 'strong': 'Aderet Eliyahu'}, 'אדרת אליהו'),
    'rav-pealim': ({'en': 'Rav Pealim', 'strong': 'Rav Pealim'}, 'רב פעלים'),
}


@lru_cache(maxsize=1)
def passage_links():
    # IDs alone can collide between volumes 01 and 02.
    links = {}
    for record in ben_ish_chai_library.load():
        for sid, _, he, en in record['segments']:
            links[record['year'], sid, he, en] = '../../ben-ish-chai/' + record['href'] + '#' + sid
    return links


def source_link(source, work):
    if work:
        url = source['url']
        if not re.fullmatch(r'https://[A-Za-z0-9.-]+/[^\s]+', url):
            raise ValueError('A direct HTTPS source link is required')
        return url
    key = (source['year'], source['segment_id'], source['he'], source['en'])
    if key not in passage_links():
        raise ValueError(f"Unknown or changed bilingual segment {source['segment_id']}")
    return passage_links()[key]


def cycles(folder=FOLDER):
    return sorted(int(p.stem) for p in folder.glob('*.json') if p.stem.isdigit() and int(p.stem) > FIRST_CYCLE)


def load(cycle, folder=FOLDER):
    path = folder / f'{cycle}.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema') != 1 or data.get('reading_cycle') != cycle:
        raise ValueError(f'Unexpected Ben Ish Chai reading cycle in {path.name}')
    start, end = (date.fromisoformat(data[k]) for k in ('cycle_start', 'next_cycle_start'))
    if (start.isoformat() != data['cycle_start'] or end.isoformat() != data['next_cycle_start']
            or start.weekday() != 5 or end.weekday() != 5 or start.year != cycle - 3761
            or end.year != start.year + 1 or start.month not in (9, 10) or end.month not in (9, 10)
            or (end - start).days not in (350, 357, 378, 385)):
        raise ValueError(f'Reading cycle dates out of order in {path.name}')
    if cycle == 5788 and (data['cycle_start'], data['next_cycle_start']) != ('2027-10-30', '2028-10-14'):
        raise ValueError('Dates disagree with the 5788 annual course')
    entries = data['editions']
    if [e['number'] for e in entries] != list(range(1, 55)):
        raise ValueError(f'All 54 individual Parashot must have an essence ({path.name})')
    if len({normalize(e['parashah']['he']) for e in entries}) != 54:
        raise ValueError(f'Duplicate Parashah in {path.name}')
    work = data.get('work_id')
    if work is not None and (cycle < 5789 or work not in OTHER_WORKS):
        raise ValueError('Unexpected annual work')
    canonical = first.load()
    seen = set()
    for entry in entries:
        if [v['number'] for v in first.resolve(entry['parashah'], canonical)] != [entry['number']]:
            raise ValueError('Parashah number and name disagree')
        for name in ('parashah', 'title', 'essence'):
            value = entry[name]
            if set(value) != {'en', 'he'} or not value['en'].strip() or not re.search('[א-ת]', value['he']):
                raise ValueError('An English/Hebrew essence is incomplete')
        source = entry['source']
        sid = source['segment_id']
        if sid in seen:
            raise ValueError(f'Duplicate passage in {path.name}')
        seen.add(sid)
        if work:
            if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', sid) or sid.startswith('BIH-')
                    or not source['edition'].strip() or not source['license'].strip()):
                raise ValueError('Missing edition, license or segment ID')
        elif (type(source['year']) is not int or source['year'] not in LABELS
              or not re.fullmatch(r'BIH-\d{7}(?:-\d+)?', sid)):
            raise ValueError('Only identified Ben Ish Chai passages may be used')
        if (not source['section'].strip() or not source['chapter']['en'].strip()
                or not re.search('[א-ת]', source['chapter']['he']) or not re.search('[א-ת]', source['he'])):
            raise ValueError('Incomplete bilingual source reference')
        raw = json.dumps({k: source[k] for k in ('he', 'en')}, ensure_ascii=False, sort_keys=True)
        if not source['en'].strip() or sha256(raw.encode()).hexdigest() != source['sha256']:
            raise ValueError('The bilingual source passage has changed')
        source_link(source, work)
    if cycle == 5788:
        years = [e['source']['year'] for e in entries]
        if years.count(2) != 47 or years.count(0) != 7:
            raise ValueError('5788 requires 47 Second Year chapters and 7 Derashot')
    return data


def resolve(parashah, data):
    """Hebrew spellings and doubled portions, exactly as for 5787."""
    result = first.resolve(parashah, data)
    if len(result) == 2 and tuple(e['number'] for e in result) not in {
            (22, 23), (27, 28), (29, 30), (32, 33), (39, 40), (42, 43), (51, 52)}:
        raise ValueError('Unexpected double portion')
    return result


def component(entries, data):
    other = data.get('work_id')
    if other:
        label = OTHER_WORKS[other]
    else:
        years = [e['source']['year'] for e in data['editions']]
        label = LABELS[max((e['source']['year'] for e in entries), key=years.count)]
    studies = []
    for entry in entries:
        source = entry['source']
        prefix = {'en': '', 'he': ''} if other else SECTION[source['year']]
        section = {'en': 'Introduction', 'he': 'פתיחה'} if source['section'] == 'introduction' else {
            lang: prefix[lang] + source['section'] for lang in ('en', 'he')}
        work = label if other else LABELS[source['year']]
        href = escape(source_link(source, other), quote=True)
        reference = {'en': work[0]['strong'] + ' · ' + source['chapter']['en'] + ' · ' + section['en'],
                     'he': work[1] + ' · ' + source['chapter']['he'] + ' · ' + section['he']}
        if other:
            for lang in reference:
                reference[lang] += ' · ' + source['edition'] + ' · ' + source['license']
        studies.append('<div class="bic-study" data-bic-parashah="' + str(entry['number']) + '">'
                       + '<p class="bic-parashah">' + pair(entry['parashah']) + '</p>'
                       + '<h3>' + pair(entry['title']) + '</h3>'
                       + '<div class="paragraph-pair bic-copy">' + pair(entry['essence'], 'p') + '</div>'
                       + '<p class="bic-source"><a href="' + href + '">' + pair(reference) + '</a></p></div>')
    return ('<section class="ben-ish-chai-essence" ' + MARKER + '="' + str(data['reading_cycle'])
            + '" aria-labelledby="bic-heading">'
            + '<div class="bic-heading"><h2 id="bic-heading">'
            + pair({'en': 'Ben Ish Chai · Essence', 'he': 'בן איש חי · תמצית'}) + '</h2>'
            + '<p class="bic-year"><span class="l-en" lang="en" dir="ltr">'
            + ('' if other else '<em>' + escape(label[0]['en']) + '</em>')
            + '<strong>' + escape(label[0]['strong']) + '</strong></span>'
            + '<span class="l-he" lang="he" dir="rtl"><strong>' + escape(label[1]) + '</strong></span></p></div>'
            + ''.join(studies) + '</section>')


def render(text, entries, data, prefix='../../'):
    doc = Document(text)
    questions = [n for n in doc.nodes if n.has('guiding-question')]
    if len(questions) != 1:
        raise ValueError('Expected one guiding question on the Parashah lesson')
    existing = [n for n in doc.nodes if MARKER in n.attrs]
    if len(existing) > 1: raise ValueError('Duplicate Ben Ish Chai essence')
    if existing and existing[0].attrs[MARKER] != str(data['reading_cycle']):
        raise ValueError('Cannot overwrite another reading cycle')
    markup = component(entries, data)
    edits = [(existing[0].start, existing[0].end, markup)] if existing else [
        (questions[0].start, questions[0].start, markup)]
    href = prefix + 'assets/' + STYLESHEET
    if not any(n.tag == 'link' and n.attrs.get('href') == href for n in doc.nodes):
        head = next(n for n in doc.nodes if n.tag == 'head')
        edits.append((head.closing_start, head.closing_start, '<link rel="stylesheet" href="' + href + '">\n'))
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def apply(site, folder=FOLDER):
    catalogue = json.loads((site / 'data/catalogue.json').read_text(encoding='utf-8'))
    report, changed = {}, []
    previous = first.load()
    used = {e['source']['segment_id'] for e in previous['editions']}
    prepared = []
    for cycle in cycles(folder):
        data = load(cycle, folder)
        if data['cycle_start'] < previous['next_cycle_start'] or (
                cycle == previous['reading_cycle'] + 1 and data['cycle_start'] != previous['next_cycle_start']):
            raise ValueError('Overlapping or inconsistent cycle boundaries')
        ids = {e['source']['segment_id'] for e in data['editions']}
        if used & ids:
            raise ValueError('Passage repeated from an earlier reading cycle')
        used.update(ids)
        prepared.append(data)
        previous = data
    for data in prepared:
        cycle = data['reading_cycle']
        updated_here = []
        for edition in catalogue['editions']:
            if not data['cycle_start'] <= edition['target_shabbat'] < data['next_cycle_start']:
                continue
            entries = resolve(edition['parashah'], data)
            if not entries: continue
            eid = edition['id']
            if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', eid): raise ValueError('Unsafe lesson identity')
            page = site / 'shiur' / eid / 'index.html'
            if not page.is_file(): raise ValueError(f'Missing published lesson {eid}')
            original = page.read_text(encoding='utf-8')
            updated = render(original, entries, data)
            if updated != original:
                page.write_text(updated, encoding='utf-8')
                updated_here.append(eid)
        report[cycle] = updated_here
        changed += updated_here
    if changed:
        shutil.copyfile(ROOT / 'reader' / STYLESHEET, site / 'assets' / STYLESHEET)
    return {'reading_cycles': list(report), 'updated_lessons': report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, default=ROOT / '_site')
    args = parser.parse_args()
    result = apply(args.site)
    print(json.dumps(result, ensure_ascii=False))
    catalogue = json.loads((args.site / 'data/catalogue.json').read_text())
    for year in sorted({int(m[1]) for e in catalogue['editions']
                        if (m := re.match(r'^([0-9]{4})-[0-9]{2}-[a-z].*-halacha$', e['id']))}):
        if year > FIRST_CYCLE and year not in result['reading_cycles']:
            print(f'::warning::No {year}.json supplied. Released course pages remain available without essences.')


if __name__ == '__main__': main()
