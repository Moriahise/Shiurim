# Ben Ish Chai · reading cycles from 5788

The annual lessons and the shorter bilingual essences have separate inputs.
The publisher supplies released lessons. The Pages build adds an essence only
to an existing lesson listed in the catalogue. It never schedules a release,
creates a lesson, grants approval or calls a model.

| Reading cycle | First Shabbat | Work |
| --- | --- | --- |
| 5787 | 2026-10-10 | Shana Rishona, handled by the original step |
| 5788 | 2027-10-30 | Shana Sheniya, with seven individually attributed Derashot |
| 5789 | 2028-10-14 | Derashot proposed in the supplied rotation, subject to annual selection |
| 5790 | 2029-10-06 | Select one work for the year, for example Aderet Eliyahu or Rav Pealim |

## Annual handoff

1. Select the work and confirm the edition, publication rights, Israel calendar
   and 54 individual source mappings. Check the original passage, translation
   and editorial summary together. Reserve unused segments across all years.
2. Supply one reviewed, public-ready UTF-8 file in this directory, named
   `<year>.json`. Files here are public immediately, including the passages.
   Keep drafts and review documents outside this repository. A producer such
   as Ilan Chai can supply that file. This build never fetches an external plan.
3. Run `python3 -m unittest discover -s reader/tests -q`. Publish Shiurim runs
   these tests on every main push. The additional step follows the unchanged
   First Year step and precedes the weekly study panel.
4. Check the first released lesson, a double portion and the final reading.
   The source link must open the cited passage. The source sheet, holiday
   guides and Haftarot receive no essence. Rebuilding cannot duplicate a block.

The release time and the date of the reading are distinct. The half-open
interval runs from Shabbat Bereshit through the day before the next Bereshit.
An earlier Wednesday release uses the lesson's target date. A missing file
leaves that cycle untouched. An invalid file stops a new deployment before
upload. Correct or revert just that file and rebuild. Previously deployed
pages remain available. No yearly workflow edit is needed.

## File contract

Use the structure of [5787.json](5787.json) with schema 1, numeric
`reading_cycle`, ISO `cycle_start` and `next_cycle_start`, Hebrew `aliases`
and `editions` numbered 1–54. Each entry supplies EN/HE pairs for `parashah`,
`title` and `essence`. The latter is an editorial summary. Its `source`
contains the original `segment_id`, bilingual `chapter`, string `section`,
`he`, `en` and `sha256`. Compute the digest over UTF-8 bytes of
`json.dumps({"he": he, "en": en}, ensure_ascii=False, sort_keys=True)`.

For the four local volumes, set source `year` to 0 (Derashot), 1 (First Year)
or 2 (Second Year). The reader checks the full bilingual passage against
the local edition and links to the matched segment. The 5788 file uses
47 Second Year selections and seven Derashot. Retain the actual chapter
and work when a portion needs a substitute.

From 5789 an alternative volume may use top-level `work_id` equal to
`aderet-eliyahu` or `rav-pealim`. In place of `year`, provide each source's
`edition`, `license` and direct HTTPS `url`. Use stable work-specific IDs
outside the BIH namespace and include the reference notation in `section`.
External editions require source verification before handoff. The reader
checks the supplied checksum and attribution fields offline.

The final build counts annual course HTML separately, with a 10 MB limit
per indexed course. The original export, archive and other reader limits
remain in force. Check the reported size before adding each full course.
