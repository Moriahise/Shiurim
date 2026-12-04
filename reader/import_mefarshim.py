"""Store the complete Torah commentaries of six Mefarshim locally, verse by verse.

    Ramban · Abarbanel · Ibn Ezra · Or HaChaim · Rabbenu Bachya · Sforno

Source: Sefaria. Hebrew in a freely licensed edition; English from openly licensed
translations (Public Domain, CC0, CC-BY, CC-BY-SA), chosen per verse in the order
given below; for Ibn Ezra also Strickman/Silver (CC-BY-NC, non-commercial use).
Where no English exists for a verse, the Hebrew stands alone.

Result: reader/editions/mefarshim/<book>/<commentator>.json.gz
The Pages build reads only these files and never contacts Sefaria.

    python3 reader/import_mefarshim.py            # all commentators, all books
    python3 reader/import_mefarshim.py ramban     # one commentator
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parashah_aids import BOOKS, clean, get_json  # noqa: E402

OUT = Path(__file__).resolve().parent / "editions" / "mefarshim"
OPEN = {"Public Domain", "CC0", "CC-BY", "CC-BY-SA"}
# The only complete English Ibn Ezra on Sefaria is licensed for non-commercial reuse.
# Shiurim is a free, non-commercial learning site; the licence is named at every verse.
STRICKMAN = ("Ibn Ezra's commentary on the Pentateuch, tran. and annot. by H. Norman Strickman and Arthur M. Silver. "
             "Menorah Pub., 1988-2004")
NONCOMMERCIAL = {STRICKMAN}
SEFER = dict(zip(BOOKS, ("Bereshit", "Shemot", "Vayikra", "Bamidbar", "Devarim"), strict=True))
COMMUNITY = "Sefaria Community Translation"

# key, English name, Hebrew name, Sefaria title pattern, Hebrew editions, English editions (by preference)
COMMENTATORS = (
    ("ramban", "Ramban", "רמב״ן", "Ramban on {book}",
     ["Sefaria Vocalized Edition"],
     ["Commentary on the Torah by Ramban (Nachmanides). Translated and annotated by Charles B. Chavel. "
      "New York, Shilo Pub. House, 1971-1976", COMMUNITY]),
    ("abarbanel", "Abarbanel", "אברבנאל", "Abarbanel on Torah, {book}",
     ["Torah Commentary of Yitzchak Abarbanel, Warsaw 1862"],
     [COMMUNITY]),
    ("ibn-ezra", "Ibn Ezra", "אבן עזרא", "Ibn Ezra on {book}",
     ["Piotrkow, 1907-1911", "Wikisource Mikraot Gedolot", "On Your Way"],
     ["Ibn Ezra on the Pentateuch; trans. by Jay F. Shachter", STRICKMAN, COMMUNITY]),
    ("or-hachaim", "Or HaChaim", "אור החיים", "Or HaChaim on {book}",
     ["Sefaria Vocalized Edition", "On Your Way"],
     ["Or Hachayim, trans. Eliyahu Munk", COMMUNITY]),
    ("rabbenu-bachya", "Rabbenu Bachya", "רבנו בחיי", "Rabbeinu Bahya, {sefer}",
     ["Sefaria Vocalized Edition", "Midrash Rabbeinu Bachya [ben Asher]. Warsaw, 1878"],
     ["Torah Commentary by Rabbi Bachya ben Asher, trans. Eliyahu Munk, 1998.", COMMUNITY]),
    ("sforno", "Sforno", "ספורנו", "Sforno on {book}",
     ["Sefaria Vocalized Edition", "On Your Way"],
     ["Eliyahu Munk, HaChut Hameshulash", COMMUNITY, "Wikisource"]),
)


def introductions(title, book):
    """Refs of the named (non-default) text nodes that belong to this book: introductions, forewords."""
    index = get_json("v2/raw/index/" + quote(title))
    schema, prefix = index["schema"], index["title"]
    for node in schema.get("nodes", []):
        if node.get("key") == book:          # Abarbanel: one index, one node per book
            schema, prefix = node, f"{prefix}, {book}"
            break
    for node in schema.get("nodes", []):
        if node.get("default") or node.get("nodeType") != "JaggedArrayNode" or node.get("depth") != 1:
            continue
        name = node.get("sharedTitle") or next(
            (t["text"] for t in node.get("titles", []) if t["lang"] == "en" and t.get("primary")), node["key"])
        yield f"{prefix}, {name}"


def available(title):
    """Openly licensed editions of a work: {(language, versionTitle): metadata}."""
    listing = get_json("texts/versions/" + quote(title)) or []
    return {(v["language"], v["versionTitle"].strip()): v for v in listing
            if (v.get("license") in OPEN or (v.get("license") == "CC-BY-NC" and v["versionTitle"].strip() in NONCOMMERCIAL))
            and not v["versionTitle"].strip().endswith("]")}


def fetch(ref, language, title):
    full = {"he": "hebrew", "en": "english"}[language]
    try:
        data = get_json(f"v3/texts/{quote(ref)}?version={quote(full + '|' + title)}", delay=0.3)
    except HTTPError as error:  # a work without this introduction node
        if error.code == 400:
            return None
        raise
    for v in (data or {}).get("versions", []):
        if v["language"] == language:
            return v["text"]
    return None


def flat(value):
    if isinstance(value, list):
        return [x for item in value for x in flat(item)]
    text = clean(value)
    return [text] if text else []


def credit(meta):
    return {"title": meta["versionTitle"].strip(), "source": meta.get("versionSource") or "https://www.sefaria.org/",
            "license": meta["license"]}


def import_book(key, name, hebrew_name, pattern, he_titles, en_titles, book):
    title = pattern.format(book=book, sefer=SEFER[book])
    editions = available(title)
    he_title = next((t for t in he_titles if ("he", t) in editions), None)
    if he_title is None:
        raise ValueError(f"No open Hebrew edition of {title}")
    en_titles = [t for t in en_titles if ("en", t) in editions]
    base = title  # default node
    he = fetch(base, "he", he_title) or []
    en = {t: fetch(base, "en", t) or [] for t in en_titles}
    used = []
    chapters = {}
    for c, verses in enumerate(he, start=1):
        for v, segments in enumerate(verses, start=1):
            original = flat(segments)
            if not original:
                continue
            entry = {"he": original}
            for t in en_titles:
                try:
                    translated = flat(en[t][c - 1][v - 1])
                except (IndexError, TypeError):
                    translated = []
                if translated:
                    if t not in used:
                        used.append(t)
                    entry["en"], entry["e"] = translated, used.index(t)
                    break
            chapters.setdefault(str(c), {})[str(v)] = entry
    intro = []
    for ref in introductions(title, book) if (book == BOOKS[0] or key != "rabbenu-bachya") else []:
        original = flat(fetch(ref, "he", he_title) or [])
        if not original:
            continue
        translated = []
        for t in en_titles:
            translated = flat(fetch(ref, "en", t) or [])
            if translated:
                if t not in used:
                    used.append(t)
                break
        part = {"ref": ref, "he": original}
        if translated:
            part["en"], part["e"] = translated, used.index(t)
        intro.append(part)
    record = {
        "key": key, "en": name, "he": hebrew_name, "work": title, "book": book,
        "url": "https://www.sefaria.org/" + quote(title.replace(" ", "_")),
        "versions": {"he": credit(editions[("he", he_title)]), "en": [credit(editions[("en", t)]) for t in used]},
        "intro": intro, "chapters": chapters,
    }
    path = OUT / book.lower() / f"{key}.json.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as file:
        json.dump(record, file, ensure_ascii=False, separators=(",", ":"))
    verses = sum(map(len, chapters.values()))
    english = sum(1 for ch in chapters.values() for x in ch.values() if "en" in x)
    print(f"{title}: {verses} verses, {english} with English, {len(intro)} introductions")


def main(argv=None):
    wanted = set(argv if argv is not None else sys.argv[1:])
    for key, name, hebrew_name, pattern, he_titles, en_titles in COMMENTATORS:
        if wanted and key not in wanted:
            continue
        for book in BOOKS:
            import_book(key, name, hebrew_name, pattern, he_titles, en_titles, book)


if __name__ == "__main__":
    main()
