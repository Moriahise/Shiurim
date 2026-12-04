"""Extract the German translation from the five typeset Hirsch PDFs.

The parallel German column uses 11-point Cambria. Commentary and the Hebrew
column use other fonts or sizes. The printed verse references are checked against
Shiurim's existing Chumash cache. Requires PyMuPDF for this manual import only.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import json
import re

READER = Path(__file__).resolve().parent
DATA = READER / 'editions' / 'hirsch'
PDFS = {
    'Genesis': 'Genesiso01-mit-Index-Rahmen-verschieben.pdf',
    'Exodus': 'Exodus-with-Index.pdf',
    'Leviticus': 'Levitikus-2023-mit-Index-bloch-zur-Seitenzahl.pdf',
    'Numbers': 'Numeri-2023-with-index.pdf',
    'Deuteronomy': 'Deuteronomium-with-Index.pdf',
}
CHAPTER = re.compile(r'^Kap\.?\s*(\d+)\s*[.,:]\s*', re.I)
VERSE = re.compile(r'(?<!\S)(?:V(?:ers)?\.?\s*)?(\d{1,3})(?:[.,]\s*|\s+(?=[A-ZÄÖÜ]))')
# Recover missing, repeated or misprinted numbers in the supplied edition.
# Page numbers in this map refer to the PDF, including front matter.
REFERENCE_FIXES = {
    ('Genesis', 198, '28 den Obal'): '28. den Obal',
    ('Leviticus', 101, '18.  Und  wenn'): '13.  Und  wenn',
    ('Leviticus', 270, 'Denn ich, Gott'): '45. Denn ich, Gott',
    ('Leviticus', 639, '8 Am Sabbath'): '8. Am Sabbath',
    ('Numbers', 90, '8. Und es scheert'): '18. Und es scheert',
    ('Numbers', 257, 'und Aharon: Sondert'): 'und Aharon: 21. Sondert',
    ('Numbers', 281, '22. Alles Mark'): '12. Alles Mark',
    ('Numbers', 288, '21. Gott sagte'): '20. Gott sagte',
    ('Deuteronomy', 123, '29. Die Bilder'): '25. Die Bilder',
    ('Deuteronomy', 161, '9. und was'): '5. und was',
}
# In the Genesis PDF these blocks contain Hebrew with an empty German column.
GENESIS_RESUMES = {402: (25, 20), 440: (28, 20)}


def expected_verses():
    books = defaultdict(dict)
    for path in (READER / 'parashah-aids' / 'data').glob('*.json'):
        record = json.loads(path.read_text(encoding='utf-8'))
        chapters = books[record['book']]
        for verse in record['chumash']['verses']:
            chapter, number = verse['c'], verse['v']
            chapters[chapter] = max(chapters.get(chapter, 0), number)
    return books


def pdf_lines(path):
    import fitz

    with fitz.open(path) as document:
        for page_number, page in enumerate(document, start=1):
            lines = defaultdict(list)
            for block in page.get_text('dict', flags=fitz.TEXTFLAGS_TEXT)['blocks']:
                for line in block['lines']:
                    for span in line['spans']:
                        if span['font'].startswith('Cambria') and 10.5 <= span['size'] <= 11.3:
                            x, y = span['origin']
                            lines[round(y, 2)].append((x, span['text']))
            for _, pieces in sorted(lines.items()):
                value = ' '.join(text for _, text in sorted(pieces)).strip()
                if value:
                    yield page_number, value


def join_lines(lines):
    result = ''
    for line in lines:
        if result.endswith('\u00ad'):
            result = result[:-1] + line
        elif result.endswith('-') and line[0].islower():
            result += line
        else:
            result += ' ' + line
    return ' '.join(result.replace('\u00ad', '').split())


def gather(book, lines, chapters):
    chapter = number = 0
    rows = {}
    active = None
    last_page = None
    for page, line in lines:
        for (edition, location, original), replacement in REFERENCE_FIXES.items():
            if (edition, location) == (book, page) and line.startswith(original):
                line = replacement + line[len(original):]
        if book == 'Genesis' and page in GENESIS_RESUMES and page != last_page:
            chapter, number = GENESIS_RESUMES[page]
            active = None
        last_page = page
        if marker := CHAPTER.match(line):
            next_chapter = int(marker[1])
            if next_chapter != chapter + 1 or (chapter and number != chapters[chapter]):
                raise ValueError(f'Chapter boundary mismatch in {book}, PDF page {page}: {line}')
            chapter, number, active = next_chapter, 0, None
            line = line[marker.end():]
        if not chapter:
            continue
        start = 0
        for marker in VERSE.finditer(line):
            candidate = int(marker[1])
            if candidate != number + 1 or candidate > chapters[chapter]:
                if marker.start() == 0 and 1 <= candidate <= chapters[chapter]:
                    raise ValueError(f'Verse sequence mismatch in {book}, PDF page {page}: {line}')
                continue
            preceding = line[start:marker.start()].strip()
            if active is not None and preceding:
                active[1].append(preceding)
            number, start = candidate, marker.end()
            active = (page, [])
            rows[(chapter, number)] = active
        tail = line[start:].strip()
        if active is not None and tail:
            active[1].append(tail)
    return {f'{c}:{v}': [join_lines(parts), page] for (c, v), (page, parts) in rows.items()}


def build_book(job):
    book, path, chapters = job
    rows = gather(book, pdf_lines(path), chapters)
    if book == 'Genesis':
        supplemental = json.loads((DATA / 'genesis-supplement.json').read_text(encoding='utf-8'))
        if supplemental.keys() & rows.keys():
            raise ValueError('Supplement overlaps the supplied Genesis edition')
        rows.update(supplemental)
    expected = [f'{chapter}:{verse}' for chapter, max_verse in sorted(chapters.items())
                for verse in range(1, max_verse + 1)]
    if set(expected) != rows.keys() or any(not row[0] for row in rows.values()):
        raise ValueError(f'{book} has missing or extra references: {set(expected) ^ rows.keys()}')
    ordered = {ref: rows[ref] for ref in expected}
    return book, ordered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf_directory', type=Path)
    args = parser.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    expected = expected_verses()
    jobs = [(book, args.pdf_directory / pdf, expected[book]) for book, pdf in PDFS.items()]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for book, rows in pool.map(build_book, jobs):
            (DATA / f'{book.lower()}.json').write_text(
                json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(book, len(rows), flush=True)


if __name__ == '__main__':
    main()
