"""Refresh selected, license-checked sources for the weekly reader.

The Pages build reads the cached JSON and never calls Sefaria.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import quote

from parashah_aids import BOOKS, HERE, SITE, clean, get_json, verse_range

OPEN_LICENSES = {'Public Domain', 'CC0', 'CC-BY', 'CC-BY-SA'}
COMMENTATORS = (
    ('Ramban', 'רמב״ן', 'Ramban on {book}', ('hebrew', 'english')),
    ('Abarbanel', 'אברבנאל', 'Abarbanel on Torah, {book}', ('hebrew',)),
    ('Ibn Ezra', 'אבן עזרא', 'Ibn Ezra on {book}', ('hebrew',)),
    ('Or HaChaim', 'אור החיים', 'Or HaChaim on {book}', ('hebrew', 'english|Or Hachayim, trans. Eliyahu Munk')),
    ('Rabbenu Bachya', 'רבנו בחיי', 'Rabbeinu Bahya, {sefer}',
     ('hebrew', 'english|Torah Commentary by Rabbi Bachya ben Asher, trans. Eliyahu Munk, 1998.')),
    ('Sforno', 'ספורנו', 'Sforno on {book}', ('hebrew', 'english|Eliyahu Munk, HaChut Hameshulash')),
)
SEFARIA_TORAH_BOOKS = dict(zip(BOOKS, ('Bereshit', 'Shemot', 'Vayikra', 'Bamidbar', 'Devarim'), strict=True))
RAMBAM = {
    'bereshit': 'Foundations of the Torah 1:1',
    'noach': 'Kings and Wars 9:1',
    'bo': 'Leavened and Unleavened Bread 7:1',
    'yitro': 'Sabbath 29:1',
    'tazria': 'Offerings for Those with Incomplete Atonement 1:1',
    'matot': 'Vows 1:1',
    'vaetchanan': 'Reading the Shema 1:1',
    'nitzavim': 'Repentance 5:1',
}
BEN_ISH_HAI_EXPORT = ('https://storage.googleapis.com/sefaria-export/json/Halakhah/Ben%20Ish%20Hai/'
                      'Hebrew/Ben%20Ish%20Hai%20--%20Wikisource.json')
BEN_ISH_HAI_SHARED = {
    'Tazria': 'Tazria Metzora', 'Metzora': 'Tazria Metzora',
    'Achrei Mot': 'Achrei Mot Kedoshim', 'Kedoshim': 'Achrei Mot Kedoshim',
    'Behar': 'Behar Bechukotai', 'Bechukotai': 'Behar Bechukotai',
}


def versions(ref, languages):
    path = 'v3/texts/' + quote(ref.replace(' ', '_'))
    query = '&'.join(f'version={quote(language)}' for language in languages)
    record = get_json(f'{path}?{query}&fill_in_missing_segments=0', delay=0)
    return {entry['language']: entry for entry in record['versions'] if entry.get('license') in OPEN_LICENSES}


def version_credit(entry):
    return {'title': entry['versionTitle'], 'source': entry['versionSource'], 'license': entry['license']}


def work_name(pattern, book):
    return pattern.format(book=book, sefer=SEFARIA_TORAH_BOOKS[book])


def passage(en, he, ref, sources, *, kind='commentary'):
    return {
        'en': en, 'he': he, 'ref': ref, 'kind': kind,
        'url': SITE + quote(ref.replace(' ', '_')), 'versions': sources,
    }


def verse_text(data, chapter, verse):
    try:
        return data['text'][chapter - 1][verse - 1]
    except IndexError:
        return []


def classical(entry, name, hebrew, work, texts):
    if 'he' not in texts:
        raise ValueError(f'No reusable Hebrew edition of {work}')
    _, start, end = verse_range(entry["ref"])
    for chapter in range(start[0], end[0] + 1):
        first = start[1] if chapter == start[0] else 1
        last = end[1] if chapter == end[0] else 200
        for verse in range(first, last + 1):
            for i, original in enumerate(verse_text(texts['he'], chapter, verse)):
                original = clean(original)
                if not original or len(original) > 5500:
                    continue
                selected = {'he': texts['he'] | {'text': original}}
                if 'en' in texts:
                    translated = verse_text(texts['en'], chapter, verse)
                    translation = clean(translated[i]) if i < len(translated) else ''
                    if translation and len(translation) <= 9500:
                        selected['en'] = texts['en'] | {'text': translation}
                return passage(name, hebrew, f'{work} {chapter}:{verse}:{i + 1}', {
                    lang: version_credit(data) | {'text': data['text']} for lang, data in selected.items()
                })
    return None


def ben_ish_hai(entry, edition):
    name = entry['en']
    for year, english, hebrew in (
        ('Halachot 1st Year', 'Ben Ish Chai · First Year', 'בן איש חי · שנה ראשונה'),
        ('Halachot 2nd Year', 'Ben Ish Chai · Second Year', 'בן איש חי · שנה שנייה'),
    ):
        chapters = edition['text'][year]
        key = name if name in chapters else BEN_ISH_HAI_SHARED.get(name, name)
        for i, paragraph in enumerate(chapters.get(key, {}).get('Introduction', []), start=1):
            if original := clean(paragraph):
                yield passage(english, hebrew, f'Ben Ish Hai, {year}, {key}, Introduction {i}', {
                    'he': version_credit(edition) | {'text': original}
                })
                break


def rambam(ref):
    ref = f'Mishneh Torah, {ref}'
    texts = versions(ref, ['hebrew|Wikisource Mishneh Torah'])
    original = texts['he']
    return passage('Rambam · Mishneh Torah', 'רמב״ם · משנה תורה', ref, {
        'he': version_credit(original) | {'text': clean(original['text'])},
    }, kind='halakhah')


def main():
    from urllib.request import urlopen

    parashot = json.loads((HERE / 'parashot.json').read_text(encoding='utf-8'))
    jobs = [(work_name(pattern, book), languages) for book in BOOKS for _, _, pattern, languages in COMMENTATORS]
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = pool.map(lambda job: versions(*job), jobs)
        texts = {ref: result for (ref, _), result in zip(jobs, results, strict=True)}
        rambam_passages = dict(zip(RAMBAM, pool.map(rambam, RAMBAM.values()), strict=True))
    with urlopen(BEN_ISH_HAI_EXPORT, timeout=30) as response:
        edition = json.load(response)
    if edition['versionTitle'] != 'Ben Ish Hai -- Wikisource' or edition['license'] != 'Public Domain':
        raise ValueError('Ben Ish Chai export edition or license changed')
    readings = {}
    for entry in parashot:
        selected = []
        for name, hebrew, pattern, _ in COMMENTATORS:
            work = work_name(pattern, entry['book'])
            if item := classical(entry, name, hebrew, work, texts[work]):
                selected.append(item)
        selected.extend(ben_ish_hai(entry, edition))
        if entry['slug'] in rambam_passages:
            selected.append(rambam_passages[entry['slug']])
        readings[entry['slug']] = selected
    directory = HERE / 'commentaries'
    directory.mkdir(exist_ok=True)
    for book in BOOKS:
        selected = {entry['slug']: readings[entry['slug']] for entry in parashot if entry['book'] == book}
        output = directory / f'{book.lower()}.json'
        temporary = output.with_suffix('.tmp')
        temporary.write_text(json.dumps(selected, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temporary.replace(output)
    print(f'{len(readings)} portions, {sum(map(len, readings.values()))} licensed readings')


if __name__ == '__main__':
    main()
