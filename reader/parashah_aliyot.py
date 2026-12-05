"""Store the seven Aliyot of every Parashah locally (from Sefaria's Parasha structure).

    python3 reader/parashah_aliyot.py

Result: reader/parashah-aids/aliyot.json  {slug: [[[c, v], [c, v]], ... seven ranges]}
The guided learning ("Begin learning") uses it to offer the Aliyah of the day.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parashah_aids import BOOKS, get_json  # noqa: E402

AIDS = Path(__file__).resolve().parent / "parashah-aids"
RANGE = re.compile(r"^(?P<book>[A-Za-z ]+) (?P<c1>\d+):(?P<v1>\d+)[-–](?:(?P<c2>\d+):)?(?P<v2>\d+)$")


def span(ref):
    match = RANGE.match(ref)
    if not match:
        raise ValueError(f"Unexpected Aliyah reference: {ref}")
    c1, v1 = int(match["c1"]), int(match["v1"])
    c2 = int(match["c2"] or c1)
    return [[c1, v1], [c2, int(match["v2"])]]


def main():
    by_ref = {}
    for book in BOOKS:
        index = get_json(f"v2/raw/index/{book}")
        for node in index["alt_structs"]["Parasha"]["nodes"]:
            by_ref[node["wholeRef"]] = [span(ref) for ref in node["refs"]]
    result = {}
    for path in sorted((AIDS / "data").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        aliyot = by_ref.get(record["ref"])
        if aliyot is None:
            raise ValueError(f"No Aliyot for {record['slug']} ({record['ref']})")
        result[record["slug"]] = aliyot
    (AIDS / "aliyot.json").write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(result)} Parashiyot with Aliyot")


if __name__ == "__main__":
    main()
