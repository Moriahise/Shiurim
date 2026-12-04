"""Import the four supplied bilingual Ben Ish Chai volumes without rewriting the text."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import unicodedata
import xml.etree.ElementTree as ET

READER = Path(__file__).resolve().parent
DATA = READER / 'editions' / 'ben-ish-chai'

# Some printed chapters share a heading; several TXT headings say only Introduction.
HEADINGS = {
    'פתיחה': (),
    'אחרי קדושים': ('אחרי מות', 'קדושים'),
    'בהר בחוקותי': ('בהר', 'בחוקתי'),
    'תזריע': ('תזריע', 'מצורע'),
    'בא"ח שנה שניה  בהר': ('בהר', 'בחוקתי'),
}
UNLABELLED = {
    'BIH-0001010': ('Vayigash · Introduction', 'ויגש · פתיחה'),
    'BIH-0001030': ('Vayechi · Introduction', 'ויחי · פתיחה'),
    'BIH-0001135': ('Yitro · Introduction', 'יתרו · פתיחה'),
    'BIH-0002589': ('Shelach · Introduction', 'שלח · פתיחה'),
    'BIH-0002655': ('Balak · Introduction', 'בלק · פתיחה'),
}


def normalized(hebrew):
    value = ''.join(c for c in unicodedata.normalize('NFD', hebrew) if c.isalpha())
    return value.replace('בחוקותי', 'בחוקתי').replace('חקת', 'חוקת')


def references(volume, section, titles):
    hebrew = section['he']
    parts = [part.strip() for part in hebrew.split('·')]
    if len(parts) > 1 and parts[-1] == 'פתיחה':
        parts.pop()
    name = parts[-1]
    aliases = {} if volume == '01' or section['year'] == 0 else HEADINGS
    # Year One combines Tazria and Metzora. Year Two contains a distinct Metzora chapter.
    if section['year'] == 2 and name == 'תזריע':
        return ['tazria']
    keys = aliases.get(name, (name,))
    slugs = [titles[normalized(key)] for key in keys if normalized(key) in titles]
    return slugs


def read_volume(path, titles):
    root = ET.parse(path).getroot()
    volume = root.attrib['volume']
    year = {'01': 0, '02': 0, '03': 1, '04': 2}[volume]
    sections, ids = [], set()
    header = None
    for node in root:
        if node.tag == 'section':
            header = (node.findtext('en_title'), node.findtext('he_title'))
            continue
        if node.tag != 'segment' or not (header or sections):
            raise ValueError(f'Unexpected element in {path.name}: {node.tag}')
        identifier, number = node.attrib['id'], node.attrib['n']
        if not re.fullmatch(r'BIH-\d{7}(?:-\d+)?', identifier) or identifier in ids:
            raise ValueError(f'Unexpected or repeated ID in volume {volume}: {identifier}')
        ids.add(identifier)
        if identifier in {'BIH-0000794', 'BIH-0001903'}:
            year = 1 if volume == '02' else 2
        header = UNLABELLED.get(identifier, header)
        if header:
            section = {'volume': volume, 'year': year, 'en': header[0], 'he': header[1], 'segments': []}
            section['parashot'] = references(volume, section, titles)
            if not section['parashot'] and not any(word in header[0] for word in ('Hanukkah', 'Introduction')):
                raise ValueError(f'Unmapped section in volume {volume}: {header}')
            sections.append(section)
            header = None
        original, translation = node.findtext('he'), node.findtext('en')
        if not (original and original.strip() and translation and translation.strip()):
            raise ValueError(f'Incomplete bilingual segment: {volume}/{identifier}')
        sections[-1]['segments'].append([identifier, number, original, translation])
    return volume, sections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('volumes', type=Path, nargs=4)
    args = parser.parse_args()
    parashot = json.loads((READER / 'parashah-aids' / 'parashot.json').read_text(encoding='utf-8'))
    titles = {normalized(row['he']): row['slug'] for row in parashot}
    volumes = dict(read_volume(path, titles) for path in args.volumes)
    if set(volumes) != {'01', '02', '03', '04'}:
        raise ValueError('Provide the four distinct source volumes')
    counts = Counter()
    for volume, sections in sorted(volumes.items()):
        directory = DATA / volume
        directory.mkdir(parents=True, exist_ok=True)
        written = set()
        for section in sections:
            anchor = section['segments'][0][0].lower()
            output = directory / f'{anchor}.json'
            written.add(output)
            output.write_text(json.dumps(section, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            counts[(volume, 'sections')] += 1
            counts[(volume, 'segments')] += len(section['segments'])
        for stale in set(directory.glob('bih-*.json')) - written:
            stale.unlink()
    print(dict(counts))


if __name__ == '__main__':
    main()
