"""Extract the nine-point German commentary and its printed verse headings.

The five PDF editions pair an 11-point translation with a nine-point commentary.
The existing translation map provides the page sequence for resolving headings.
Unnumbered continuations retain their source pages and preceding heading.
"""
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import gzip
import json
import re
import unicodedata

from import_hirsch import PDFS

READER = Path(__file__).resolve().parent
DATA = READER / 'editions' / 'hirsch'
OUTPUT = DATA / 'commentary'
COMMENTARY_PAGES = {
    'Genesis': (9, 639), 'Exodus': (7, 618), 'Leviticus': (7, 753),
    'Numbers': (7, 521), 'Deuteronomy': (7, 592),
}
CHAPTER = re.compile(r'^Kap\.?\s*(\d{1,2})\s*[.,:]\s*', re.I)
EXPLICIT = re.compile(r'^V(?:ers)?\.?\s*(\d{1,3})(?:\s*([–—-]|u\.|und|,|\.\s)\s*(\d{1,3}))?(?=[\s.,;:]|$)', re.I)
BARE = re.compile(r'^(\d{1,3})(?:\s*([–—-]|u\.|und|,)\s*(\d{1,3}))?[.]\s+(?!\))')
GENESIS_BREAKS = {402: (25, 20, 'toldot'), 440: (28, 20, 'vayetzei')}


def clean_glyphs(text):
    return ''.join(c for c in unicodedata.normalize('NFC', text) if unicodedata.category(c) != 'Cc')


def pdf_commentary_lines(path, bounds):
    import fitz

    with fitz.open(path) as document:
        for page_number in range(bounds[0], bounds[1] + 1):
            page = document[page_number - 1]
            lines = defaultdict(list)
            for block in page.get_text('dict', flags=fitz.TEXTFLAGS_TEXT)['blocks']:
                for line in block['lines']:
                    for span in line['spans']:
                        if 8.2 <= span['size'] <= 10.25:
                            x, y = span['origin']
                            text = clean_glyphs(span['text'])
                            if text.strip() and 30 <= y <= page.rect.height - 26:
                                lines[round(y, 1)].append((x, text))
            for y, parts in sorted(lines.items()):
                value = ''.join(value for _, value in sorted(parts)).strip()
                if value and not re.fullmatch(r'[\d\s—–-]+', value):
                    yield page_number, y, value


def append_line(paragraph, line):
    if paragraph.endswith('\u00ad'):
        return paragraph[:-1] + line
    if paragraph.endswith('-') and line[0].islower():
        return paragraph + line
    return f'{paragraph} {line}'.lstrip()


def read_layout(book):
    chapters, locations, slug_of = defaultdict(list), {}, {}
    verses = json.loads((DATA / f'{book.lower()}.json').read_text(encoding='utf-8'))
    for path in (READER / 'parashah-aids' / 'data').glob('*.json'):
        portion = json.loads(path.read_text(encoding='utf-8'))
        if portion['book'] == book:
            for verse in portion['chumash']['verses']:
                c, v = verse['c'], verse['v']
                slug_of[(c, v)] = portion['slug']
    for key, (_, page, *_) in verses.items():
        c, v = map(int, key.split(':'))
        chapters[c].append(v)
        if page:
            locations[(c, v)] = page
    return chapters, locations, slug_of


def references(book, lines):
    chapters, locations, slug_of = read_layout(book)
    order = sorted((p, c, v) for (c, v), p in locations.items())
    first_pages = {c: min(p for (chapter, _), p in locations.items() if chapter == c) for c in chapters}
    blocks = defaultdict(list)
    anchor = None
    page = 0
    group = None
    previous_y = 0
    for p, y, text in lines:
        if p != page and book == 'Genesis' and p in GENESIS_BREAKS:
            c, n, slug = GENESIS_BREAKS[p]
            anchor = (c, n)
            group = {'at': None, 'pages': [p, p], 'paragraphs': []}
            blocks[slug].append(group)
        near = order[max(0, bisect_right(order, (p, 999, 999)) - 1)]
        c, v = anchor if anchor else (1, 0)
        chapter = CHAPTER.match(text)
        current = None
        if chapter:
            proposed = int(chapter[1])
            earliest = first_pages.get(proposed)
            if earliest and c <= proposed <= c + 1 and earliest - 1 <= p <= earliest + 16:
                body = text[chapter.end():]
                marker = EXPLICIT.match(body) or BARE.match(body)
                start = int(marker[1]) if marker else 1
                if start in chapters[proposed] and (proposed, start) in slug_of:
                    c = proposed
                    current = (c, start, range_end(marker, c, start, chapters))
        if current is None:
            fresh = p == page and y - previous_y >= 15
            marker = EXPLICIT.match(text) or (BARE.match(text) if fresh else None)
            if marker:
                n = int(marker[1]); chapter_options = {c, near[1]}
                valid = []
                for candidate in chapter_options:
                    seen = locations.get((candidate, n))
                    if (candidate, n) in slug_of and seen and -1 <= p - seen <= 17 and (candidate, n) >= (c, v):
                        valid.append((p - seen, candidate))
                if valid:
                    _, selected = min(valid, key=lambda item: (abs(item[0]), item[1] != c))
                    current = (selected, n, range_end(marker, selected, n, chapters))
                if book == 'Deuteronomy' and p == 591 and text.startswith('V. 19—12.'):
                    current = (34, 10, 12)
        if current:
            c, start, end = current
            anchor = (c, start)
            group = {'at': [c, start, end], 'pages': [p, p], 'paragraphs': []}
            blocks[slug_of[anchor]].append(group)
        if group is None:
            _, c, n = near
            anchor = (c, n)
            group = {'at': None, 'pages': [p, p], 'paragraphs': []}
            blocks[slug_of[anchor]].append(group)
        paragraphs = group['paragraphs']
        if not paragraphs or (p == page and y - previous_y >= 15):
            paragraphs.append(text)
        else:
            paragraphs[-1] = append_line(paragraphs[-1], text)
        group['pages'][-1] = p
        page, previous_y = p, y
    return blocks


def range_end(marker, c, start, chapters):
    if marker and marker[3]:
        endpoint = int(marker[3])
        if start <= endpoint <= max(chapters[c]):
            return endpoint
    return start


def extract(args):
    book, path = args
    return references(book, pdf_commentary_lines(path, COMMENTARY_PAGES[book]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf_directory', type=Path)
    args = parser.parse_args()
    slugs = {r['slug'] for r in json.loads((READER / 'parashah-aids' / 'parashot.json').read_text(encoding='utf-8'))}
    results = {}
    with ProcessPoolExecutor(5) as pool:
        for portions in pool.map(extract, [(book, args.pdf_directory / name) for book, name in PDFS.items()]):
            results.update(portions)
    missing = slugs - results.keys()
    if missing:
        raise ValueError(f'No commentary assigned to {sorted(missing)}')
    OUTPUT.mkdir(exist_ok=True)
    for slug, groups in sorted(results.items()):
        payload = json.dumps(groups, ensure_ascii=False, separators=(',', ':')).encode()
        (OUTPUT / f'{slug}.json.gz').write_bytes(gzip.compress(payload, compresslevel=8, mtime=0))
    print(len(results), 'portions with', sum(map(len, results.values())), 'commentary sections')


if __name__ == '__main__':
    main()
