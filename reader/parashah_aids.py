"""Weekly study aids for every Parashah, cached once in reader/parashah-aids/data/.

Which of them a repository shows is set in reader/parashah-aids/config.json
(Shiurim: Chumash with Rashi + Likkutei Sichos; Zohar: DailyZohar + Likutei Moharan).

    Chumash with Rashi   Sefaria · Hebrew: Miqra according to the Masorah (CC-BY-SA)
                         English and Rashi HE/EN: Metsudah Publications 2009 (CC-BY)
    Zohar of the week    Sefaria · Aramaic (Vocalized Zohar), Hebrew translation,
                         English: Soncino 1933 (public domain) · opening passages
    Likutei Moharan      Sefaria · Hebrew (public domain), English: Breslov Research
                         Institute (CC-BY-NC) · lesson chosen through Sefaria's links:
                         the lesson that cites the most verses of this Parashah
    Likkutei Sichos      Links to "Selections from Likkutei Sichos" (Chabad.org, SIE)
    DailyZohar           Links to the Parashah page on DailyZohar.com

The website build never contacts these sites; it reads only the cache.

    python reader/parashah_aids.py fetch               # all 54, resumes
    python reader/parashah_aids.py fetch vayeshev bo   # selected Parashot
    python reader/parashah_aids.py fetch all --refresh # reload everything
    python reader/parashah_aids.py status
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent / "parashah-aids"
DATA = HERE / "data"
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
SOURCES = set(CONFIG["sources"])   # which material this repository shows
API = "https://www.sefaria.org/api/"
SITE = "https://www.sefaria.org/"
AGENT = "Shiurim reader cache (https://moriahise.github.io/Shiurim/)"
BOOKS = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]
HE_TORAH = "Miqra according to the Masorah"
EN_TORAH = "Metsudah Chumash, Metsudah Publications, 2009"
RASHI = "Rashi Chumash, Metsudah Publications, 2009"
EN_TORAH_FALLBACK = "The Holy Scriptures: A New Translation (JPS 1917)"
RASHI_FALLBACK = "Pentateuch with Rashi's commentary by M. Rosenbaum and A.M. Silbermann, 1929-1934"
ZOHAR_AR = "Vocalized Zohar, Israel 2013"
ZOHAR_HE = "Hebrew Translation"
ZOHAR_EN = "The Zohar; London, Soncino Press, 1933"
ZOHAR_LIMIT = 12_000        # characters of English per weekly Zohar excerpt (size budget)
MOHARAN_LIMIT = 45_000      # characters per language before the lesson continues on Sefaria
DAILYZOHAR = {
    "Bereshit": "beresheet-a", "Noach": "noach", "Lech Lecha": "lech-lecha", "Vayera": "vayera",
    "Chayei Sara": "chayeisarah", "Toldot": "toldot", "Vayetzei": "vayetze", "Vayishlach": "vayishlach",
    "Vayeshev": "vayeshev", "Miketz": "miketz", "Vayigash": "vayigash", "Vayechi": "vayechi",
    "Shemot": "shemot", "Vaera": "vaera", "Bo": "bo", "Beshalach": "beshalach", "Yitro": "yitro",
    "Mishpatim": "mishpatim", "Terumah": "terumah", "Tetzaveh": "tetzaveh", "Ki Tisa": "ki-tisa",
    "Vayakhel": "vayakhel", "Pekudei": "pekudei", "Vayikra": "vayikra", "Tzav": "tzav",
    "Shmini": "shemini", "Tazria": "tazria", "Metzora": "metzora", "Achrei Mot": "acharei-mot",
    "Kedoshim": "kedoshim", "Emor": "emor", "Behar": "behar", "Bechukotai": "bechukotai",
    "Bamidbar": "bamidbar", "Nasso": "naso", "Beha'alotcha": "behaalotcha", "Sh'lach": "shlach-lecha",
    "Korach": "korach", "Chukat": "chukat", "Balak": "balak", "Pinchas": "pinchas", "Matot": "matot",
    "Masei": "masei", "Vaetchanan": "vaetchanan", "Eikev": "ekev", "Re'eh": "reeh",
    "Shoftim": "shoftim", "Ki Teitzei": "ki-tetze", "Ki Tavo": "ki-tavo", "Nitzavim": "nitzavim",
    "Vayeilech": "vayelech", "Ha'Azinu": "haazinu", "V'Zot HaBerachah": "vezot-habracha",
}


# ---------------------------------------------------------------- network
_last = [0.0]


def get_json(path, delay=0.6):
    url = API + path
    for attempt in range(4):
        wait = _last[0] + delay - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()
        try:
            with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=90) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code == 404:
                return None
            if attempt == 3:
                raise
        except (URLError, OSError, ValueError):
            if attempt == 3:
                raise
        time.sleep(3 * (attempt + 1))


def texts(ref, *versions):
    query = "&".join("version=" + quote(v, safe="|") for v in versions)
    return get_json("v3/texts/" + quote(ref) + ("?" + query if query else ""))


def version(data, language, title=None):
    for v in (data or {}).get("versions", []):
        if v["language"] == language and (title is None or v["versionTitle"] == title):
            return v
    return None


def has_text(value):
    if isinstance(value, list):
        return any(has_text(v) for v in value)
    return bool(value and str(value).strip())


# ---------------------------------------------------------------- sanitising
class Clean(HTMLParser):
    KEEP = {"b", "strong", "i", "em", "small", "br", "sup", "sub"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.stack = [], 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        footnote = (tag == "sup" and "footnote-marker" in (a.get("class") or "")) or \
                   (tag == "i" and ("footnote" in (a.get("class") or "") or "data-commentator" in a))
        if self.skip or footnote:
            self.skip += tag not in {"br"}
            self.stack.append((tag, "skip"))
            return
        if tag == "br":
            self.out.append("<br>")
            return
        keep = tag in self.KEEP
        self.stack.append((tag, keep))
        if keep:
            self.out.append(f"<{tag}>")

    def handle_endtag(self, tag):
        while self.stack:
            open_tag, keep = self.stack.pop()
            if keep == "skip":
                self.skip -= 1
            elif keep:
                self.out.append(f"</{open_tag}>")
            if open_tag == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(escape(data, quote=False))


def clean(value):
    if not value:
        return ""
    parser = Clean()
    parser.feed(str(value))
    parser.close()
    html = "".join(parser.out)
    html = html.replace("\xa0", " ")
    html = re.sub(r"\s*\{[ספ]\}\s*", " ", html)
    return re.sub(r"\s+", " ", html).strip()


# ---------------------------------------------------------------- Parashot
def parashot():
    cached = HERE / "parashot.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8"))
    out = []
    for book in BOOKS:
        index = get_json("index/" + book)
        for node in index["alts"]["Parasha"]["nodes"]:
            names = {t["lang"]: t["text"] for t in node["titles"] if t.get("primary")}
            out.append({"n": len(out) + 1, "en": names["en"], "he": names["he"], "book": book, "ref": node["wholeRef"],
                        "slug": re.sub(r"[^a-z0-9]+", "-", names["en"].lower().replace("'", "")).strip("-")})
    cached.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def verse_range(ref):
    """'Genesis 25:19-28:9' -> (book, (25,19), (28,9))"""
    match = re.fullmatch(r"(.+) (\d+):(\d+)-(?:(\d+):)?(\d+)", ref)
    book, c1, v1, c2, v2 = match.groups()
    return book, (int(c1), int(v1)), (int(c2 or c1), int(v2))


def walk_verses(start, end, text):
    """Yield (chapter, verse, value); a Parashah within one chapter comes as one list."""
    chapter, verse = start
    chapters = text if start[0] != end[0] else [text]
    for i, values in enumerate(chapters):
        for j, value in enumerate(values):
            yield chapter + i, (verse + j if i == 0 else j + 1), value


# ---------------------------------------------------------------- sources
def chumash(entry):
    book, start, end = verse_range(entry["ref"])
    data = texts(entry["ref"], "hebrew|" + HE_TORAH, "english|" + EN_TORAH)
    he, en = version(data, "he", HE_TORAH), version(data, "en", EN_TORAH)
    en_title = EN_TORAH
    if not en or not has_text(en["text"]):
        en = version(texts(entry["ref"], "english|" + EN_TORAH_FALLBACK), "en")
        en_title = EN_TORAH_FALLBACK
    english = {(c, v): t for c, v, t in walk_verses(start, end, en["text"])}
    verses = [{"c": c, "v": v, "he": clean(t), "en": clean(english.get((c, v), ""))}
              for c, v, t in walk_verses(start, end, he["text"])]

    rashi_ref = "Rashi on " + entry["ref"]
    data = texts(rashi_ref, "hebrew|" + RASHI, "english|" + RASHI)
    rh, re_ = version(data, "he", RASHI), version(data, "en", RASHI)
    rashi_title = RASHI
    if not rh or not has_text(rh["text"]):
        data = texts(rashi_ref, "hebrew|" + RASHI_FALLBACK, "english|" + RASHI_FALLBACK)
        rh, re_ = version(data, "he"), version(data, "en")
        rashi_title = RASHI_FALLBACK
    english = {(c, v): t for c, v, t in walk_verses(start, end, re_["text"] if re_ else [])}
    rashi = {}
    for c, v, comments in walk_verses(start, end, rh["text"]):
        if not comments:
            continue
        en_comments = english.get((c, v)) or []
        rashi[f"{c}:{v}"] = [{"he": clean(h), "en": clean(en_comments[i] if i < len(en_comments) else "")}
                             for i, h in enumerate(comments) if clean(h)]
    return {
        "ref": entry["ref"], "heRef": data.get("heRef", "") if data else "",
        "verses": verses, "rashi": rashi,
        "versions": {"he": HE_TORAH, "en": en_title, "rashi": rashi_title},
        "licenses": {"he": "CC-BY-SA", "en": "CC-BY" if en_title == EN_TORAH else "Public Domain",
                     "rashi": "CC-BY" if rashi_title == RASHI else "Public Domain"},
        "url": SITE + quote(entry["ref"].replace(" ", "_")) + "?with=Rashi",
    }


_zohar_nodes = None


def zohar_section(entry):
    global _zohar_nodes
    if _zohar_nodes is None:
        index = get_json("v2/raw/index/Zohar")
        _zohar_nodes = {n["key"]: n for n in index["schema"]["nodes"]}
    return _zohar_nodes.get(entry["en"])


def zohar(entry):
    node = zohar_section(entry)
    if not node:
        return None
    section = "Zohar, " + node["key"]
    data = texts(section, "hebrew|" + ZOHAR_AR, "hebrew|" + ZOHAR_HE, "english|" + ZOHAR_EN)
    ar, he, en = version(data, "he", ZOHAR_AR), version(data, "he", ZOHAR_HE), version(data, "en", ZOHAR_EN)
    if not ar:
        return None
    paragraphs, used, last = [], 0, None
    for e, essay in enumerate(ar["text"]):
        for p, aramaic in enumerate(essay):
            pick = lambda v: (v["text"][e][p] if v and e < len(v["text"]) and p < len(v["text"][e]) else "")
            english = clean(pick(en))
            paragraphs.append({"ref": f"{e + 1}:{p + 1}", "ar": clean(aramaic), "he": clean(pick(he)), "en": english})
            used += len(english) or len(clean(aramaic)) // 2
            last = f"{e + 1}:{p + 1}"
            if used >= ZOHAR_LIMIT:
                break
        if used >= ZOHAR_LIMIT:
            break
    he_title = next((t["text"] for t in node["titles"] if t["lang"] == "he" and t.get("primary")), "")
    return {
        "section": section, "he_section": "זהר, " + he_title,
        "ref": f"{section} 1:1-{last}", "paragraphs": paragraphs,
        "complete": len(paragraphs) == sum(len(x) for x in ar["text"]),
        "versions": {"ar": ZOHAR_AR, "he": ZOHAR_HE, "en": ZOHAR_EN},
        "licenses": {"ar": ar.get("license", "unknown"), "he": (he or {}).get("license", "unknown"), "en": "Public Domain"},
        "url": SITE + quote(section.replace(" ", "_")),
    }


def zohar_link(entry):
    node = zohar_section(entry)
    if not node:
        return None
    he = next((t["text"] for t in node["titles"] if t["lang"] == "he" and t.get("primary")), "")
    section = "Zohar, " + node["key"]
    return {"section": section, "he_section": "זהר, " + he, "url": SITE + quote(section.replace(" ", "_"))}


def moharan_lessons():
    for n in range(1, 287):
        yield f"Likutei Moharan {n}"
    for n in range(1, 126):
        yield f"Likutei Moharan, Part II {n}"


def moharan_map(entries, log=print):
    """Cache which Torah verses every lesson cites, then rank lessons per Parashah."""
    path = HERE / "moharan-links.json"
    cited = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for lesson in moharan_lessons():
        if lesson in cited:
            continue
        links = get_json("links/" + quote(lesson.replace(" ", "_")) + "?with_text=0") or []
        refs = sorted({l["ref"] for l in links if l.get("category") == "Tanakh" and l["ref"].split(" ")[0] in BOOKS})
        cited[lesson] = refs
        path.write_text(json.dumps(cited, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
        if len(cited) % 50 == 0:
            log(f"Likutei Moharan links: {len(cited)}/411")
    bounds = [(e["en"],) + verse_range(e["ref"]) for e in entries]

    def parashah_of(book, c, v):
        for name, b, start, end in bounds:
            if b == book and start <= (c, v) <= end:
                return name
        return None

    score = defaultdict(Counter)
    for lesson, refs in cited.items():
        for ref in refs:
            m = re.match(r"(\w+) (\d+)(?::(\d+))?", ref)
            if m:
                name = parashah_of(m.group(1), int(m.group(2)), int(m.group(3) or 1))
                if name:
                    score[name][lesson] += 2 if m.group(3) else 1
    ranked = sorted(((s, name, lesson) for name, counter in score.items() for lesson, s in counter.items()),
                    key=lambda x: (-x[0], x[2]))
    chosen, used = {}, set()
    for s, name, lesson in ranked:          # strongest links first, every lesson used once
        if name not in chosen and lesson not in used:
            chosen[name] = (lesson, s)
            used.add(lesson)
    for s, name, lesson in ranked:          # a Parashah left over may share a lesson
        chosen.setdefault(name, (lesson, s))
    by_book = defaultdict(Counter)          # no lesson cites it at all: the book's most cited lesson
    for lesson, refs in cited.items():
        for ref in refs:
            by_book[ref.split(" ")[0]][lesson] += 1
    for name, book, _, _ in bounds:
        if name not in chosen and by_book[book]:
            lesson, s = by_book[book].most_common(1)[0]
            chosen[name] = (lesson, -s)     # negative score marks a book-level choice
    return chosen


def moharan(lesson, score):
    data = texts(lesson, "hebrew", "english")
    he, en = version(data, "he"), version(data, "en")
    if not he:
        return None
    sections, size_he, size_en, complete = [], 0, 0, True
    en_text = en["text"] if en else []
    for i, part in enumerate(he["text"]):
        part_en = en_text[i] if i < len(en_text) else []
        h = [clean(x) for x in (part if isinstance(part, list) else [part]) if clean(x)]
        e = [clean(x) for x in (part_en if isinstance(part_en, list) else [part_en]) if clean(x)]
        size_he += sum(map(len, h)); size_en += sum(map(len, e))
        sections.append({"n": i + 1, "he": h, "en": e})
        if size_he > MOHARAN_LIMIT or size_en > MOHARAN_LIMIT:
            complete = i + 1 == len(he["text"])
            break
    return {
        "ref": lesson, "heRef": data.get("heRef", ""), "score": score, "sections": sections, "complete": complete,
        "versions": {"he": he["versionTitle"], "en": en["versionTitle"] if en else ""},
        "licenses": {"he": he.get("license", ""), "en": en.get("license", "") if en else ""},
        "url": SITE + quote(lesson.replace(" ", "_")) + "?lang=bi",
    }


# ---------------------------------------------------------------- cache
def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def path_for(entry):
    return DATA / f"{entry['n']:02d}-{entry['slug']}.json"


def fetch(names=None, refresh=False, log=print):
    entries = parashot()
    wanted = [e for e in entries if not names or e["slug"] in names or e["en"].lower() in names]
    if names and not wanted:
        raise SystemExit("Unknown Parashah. Known: " + ", ".join(e["slug"] for e in entries))
    sichos = json.loads((HERE / "sichos.json").read_text(encoding="utf-8")) if "sichos" in SOURCES else {}
    chosen = moharan_map(entries, log) if "moharan" in SOURCES else {}
    DATA.mkdir(parents=True, exist_ok=True)
    for entry in wanted:
        path = path_for(entry)
        if path.exists() and not refresh:
            continue
        record = {"schema": 1, "fetched": now(), **entry,
                  "chumash": chumash(entry) if "chumash" in SOURCES else None,
                  "zohar": zohar(entry) if "zohar_excerpt" in SOURCES else None,
                  "zohar_link": zohar_link(entry) if "zohar" in SOURCES else None,
                  "moharan": moharan(*chosen[entry["en"]]) if "moharan" in SOURCES and entry["en"] in chosen else None,
                  "sichos": sichos["by_parashah"].get(entry["en"], []) if "sichos" in SOURCES else [],
                  "dailyzohar": "https://dailyzohar.com/parasha/" + DAILYZOHAR[entry["en"]] + "/"
                  if "zohar" in SOURCES and entry["en"] in DAILYZOHAR else None}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        tmp.replace(path)
        parts = []
        if record["chumash"]:
            parts.append(f"{len(record['chumash']['verses'])} verses, {sum(map(len, record['chumash']['rashi'].values()))} Rashi")
        if record["moharan"]:
            parts.append(record["moharan"]["ref"])
        if record["zohar_link"]:
            parts.append(record["zohar_link"]["section"])
        if record["sichos"]:
            parts.append(f"{len(record['sichos'])} Sichos")
        log(f"{entry['n']:02d} {entry['en']}: " + ", ".join(parts))


def status():
    entries = parashot()
    print(f"{'#':>2} {'parashah':18} {'verses':>6} {'rashi':>5} {'moharan':28} {'zohar':18} sichos  KB")
    for e in entries:
        p = path_for(e)
        if not p.exists():
            print(f"{e['n']:2} {e['en']:18} —")
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        c = r.get("chumash") or {"verses": [], "rashi": {}}
        print(f"{e['n']:2} {e['en']:18} {len(c['verses']):6} {sum(map(len, c['rashi'].values())):5} "
              f"{(r.get('moharan') or {}).get('ref', '—'):28} {(r.get('zohar_link') or {}).get('section', '—')[7:]:18} "
              f"{len(r.get('sichos') or []):6} {p.stat().st_size // 1024:4}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("parashot", nargs="*", help="slugs such as vayeshev or 'all' (default)")
    f.add_argument("--refresh", action="store_true")
    sub.add_parser("status")
    args = parser.parse_args(argv)
    if args.command == "status":
        status()
    else:
        names = None if not args.parashot or args.parashot == ["all"] else [n.lower() for n in args.parashot]
        fetch(names, args.refresh)


if __name__ == "__main__":
    main()
