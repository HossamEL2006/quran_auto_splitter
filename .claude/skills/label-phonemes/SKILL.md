---
name: label-phonemes
description: Label the phoneme segments of a Quran track in its .ods labeling sheet, from the segmentation hints and the text of the verse. Use when asked to label, or pre-label, the phonemes of a track.
---

# Label the phonemes of a track

Fills `letter`, `harakah`, `madd`, `additional_notes` and `labeled_by` in
`PoC/data/<reciter>/<track>/<track>_phonemes.ods`. The clips are not listened to, so the labels are a
draft for the author to review: say so in your answer.

Read `PoC/docs/labeling.md` first: it defines the vocabulary and how sounds map to rows.

## Steps

1. Check that the `.ods` exists (step 2 of `track_manager.py` creates it), has empty label columns, and is
   not open in LibreOffice. Never delete or regenerate it.
2. Read `<track>_phonemes.txt` (start, end, hint) and find the text being recited. Take it from
   `<track>_uthmani_transcript.txt` if it exists. Otherwise, use the verses the author names. The recitation
   may start with the basmalah, repeat a phrase or stop inside a verse: the hints and the long gaps show it.
3. Write the text as it is **pronounced**, then go through the hints in order and match every one to a sound.
   All the hints and all the sounds must be used. Don't force a match: if one is missing, extra or
   contradictory, keep the hint's sound, describe the problem in `additional_notes` and report it.
4. Write the labels to a temporary file, one line per segment, tab-separated, with `-` for an empty value:
   `phoneme_id`, `phoneme_hint`, `letter`, `harakah`, `madd`, and optionally `additional_notes`.
5. From `PoC/`, with your full model name (for example `Claude Opus 5.6`):

   ```
   uv run python ../.claude/skills/label-phonemes/fill_labels.py <reciter>/<track> <labels file> "<model name>"
   ```

   It checks the vocabulary, the ids and the hints, and refuses to replace existing values.
6. Export the CSV only if asked: `export_csv` in `labeling_sheet.py`, or step 3 of `track_manager.py`.
7. Report the uncertain rows. The author validates with `validate.py`; don't change labels to make its diff pass.

## Choosing the labels

Label what is **heard**, with the hint and the duration as evidence:

| Case | Label |
| --- | --- |
| Hint is a consonant, and the next one its vowel | `letter` alone, then `harakah` or `madd` alone |
| Hint is `hamzah`, with no segment for its vowel | `hamzah` + its vowel, in one row |
| Hint is a vowel | Long in the text: `madd`. Short: `harakah`. Compare the duration with its neighbors |
| Long vowel before a silent alif wasla (أَيُّهَا ٱلۡ) | Short `harakah` |
| أَنَا when not stopping on it | The last vowel is a short `fathah` |
| Letter with a shaddah | `sokon (shaddah)`, or a `silence (shaddah)` row if the letter can't be held |
| Last letter before a stop (long gap after it) | `sokon` |
| Tanwin or ن sakinah | Apply the rule: iqlab gives `mim` + `sokon`; in ikhfa keep `non` + `sokon`; in idgham there is no ن, and the next letter gets the shaddah |
| Qalqalah | `sokon`, with `qalqalah` in `additional_notes` |

Hints are informal and differ between tracks (`7` is ح, `3` is ع, `9` is ق, `sh` or `ch` is ش), and an `a`, `i`
or `o` can be short or long. When the hint and the verse disagree, don't silently pick one: report it.

## Leave empty

- `prev_heared_letter_or_harakah` and `next_heared_letter_or_harakah`: they need listening.
- `segmented_by`, `segmentation_reviewer` and `labeling_reviewer`, unless the author says who to write.
