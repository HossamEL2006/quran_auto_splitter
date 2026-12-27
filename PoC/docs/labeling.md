# Dataset and labeling

## Files of a track

Each track lives in `data/<reciter>/<track>/`:

| File | In git | Content |
| --- | --- | --- |
| `<track>_link.txt` | yes | Source YouTube URL |
| `<track>.mp3` | no | Recitation audio |
| `<track>.aup3` | no | Audacity project with the segmentation |
| `<track>_phonemes.txt` | yes | Audacity label export: `start<TAB>end<TAB>hint`, in seconds |
| `phoneme_audios/NNN_<hint>.mp3` | no | One clip per segment |
| `<track>_phonemes.ods` | no | Spreadsheet where labels are entered |
| `<track>_phonemes.csv` | yes | Final labels, exported from the `.ods` |
| `<track>_uthmani_transcript.txt` | yes | Uthmani text of what is recited, used by `validate.py` |

## CSV columns

| Column | Meaning |
| --- | --- |
| `phoneme_id` | 1-based index, matching the clip number |
| `phoneme_hint` | Informal name typed during segmentation. **Not a label**: it is inconsistent between tracks and can be wrong |
| `start_time`, `end_time` | Seconds. Gaps are allowed; tiny overlaps exist (alkawthar rows 16 and 28) |
| `prev_heared_letter_or_harakah` | Neighboring sound faintly heard at the start of the clip |
| `letter` | Consonant heard |
| `harakah` | Vowel, sukun or shaddah state |
| `madd` | Long vowel: `alif`, `waw` or `yaa` |
| `next_heared_letter_or_harakah` | Neighboring sound faintly heard at the end of the clip |
| `audio_path` | Clip path relative to the track folder |
| `additional_notes` | Free text, often explaining an anomaly |
| `segmented_by`, `segmentation_reviewer` | Who made and who checked the segmentation. Empty if not recorded |
| `labeled_by`, `labeling_reviewer` | Who wrote and who checked the labels: a person, or the full name of a model |

The `.ods` has one more column, `play_button`, which is not exported.

## Label vocabulary

Defined in `validate.py` (`LETTERS`, `HARAKAT_CSV`, `MADD_LETTERS`). Case-sensitive.

| | | | | | |
| --- | --- | --- | --- | --- | --- |
| `alif` ا | `baa` ب | `taa` ت | `thaa` ث | `jim` ج | `7aa` ح |
| `khaa` خ | `dal` د | `thal` ذ | `raa` ر | `zay` ز | `sin` س |
| `shin` ش | `sad` ص | `dad` ض | `Taa` ط | `Daa` ظ | `3in` ع |
| `ghin` غ | `faa` ف | `9af` ق | `kaf` ك | `lam` ل | `mim` م |
| `non` ن | `haa` ه | `waw` و | `yaa` ي | `hamzah` ء | |

- `harakah`: `fathah`, `dammah`, `kasrah`, `sokon`, `sokon (shaddah)`, `silence (shaddah)`
- `madd`: `alif`, `waw`, `yaa`
- `prev_…` / `next_…`: any letter or harakah value

## How sounds map to rows

- **Consonant and vowel in one clip**: one row with both (`baa` + `kasrah`).
- **Consonant and vowel in separate clips**: a row with only `letter`, then a row with only `harakah`.
- **Long vowel**: only `madd` is filled. The matching short vowel is implied, so `harakah` stays empty.
- **Shaddah that can be held** (ل, ن, ر, م, س...): a `letter` row with `sokon (shaddah)` for the held
  sound, then a row for the vowel or madd.
- **Shaddah that cannot be held** (ء ب ت د ض ط ك ق): it is heard as a short silence. Use a row with
  only `silence (shaddah)`, then the letter and its vowel. Example, رَبِّكَ in alkawthar rows 49-50:
  `silence (shaddah)`, then `baa` + `kasrah`.
- **Tajweed**: label what is *heard*, not what is written. For example the iqlab in مِنۢ بُطُونِ is
  labeled `mim` + `sokon`.
- **Neighboring sounds**: these columns recover sounds missed by the segmentation. If a neighbor does
  not match the adjacent row, `phonemes_to_phonetic_transcript` warns and inserts the missing sound.

## Adding a track

`track_manager.py` covers steps 1 to 5. It detects which files exist, so a project can be reopened at any
step from its "Open track" list. `validate.py` covers steps 6 and 7.

1. Create the project: it downloads `<track>.mp3` and writes `<track>_link.txt`.
2. Segment it in Audacity and export the labels to `<track>_phonemes.txt`.
3. Start step 2 in the notebook. It cuts the clips with ffmpeg and creates the `.ods` (never overwritten).
4. Fill in the labels in LibreOffice. Enable macros for the "Play" links to work. The `label-phonemes` skill
   (`../.claude/skills/label-phonemes/`) can write a first draft from the hints and the verse, to be reviewed.
5. Start step 3 in the notebook. It refuses to export while a row has no `letter`, `harakah` or `madd`.
   To re-export later, remove the old CSV first, after checking that it has no edits that are missing
   from the `.ods`.
6. Run `uv run marimo edit validate.py -- --track <reciter>/<track>` from `PoC/`. The first time, it asks
   for the Uthmani text and saves it to `<track>_uthmani_transcript.txt`. The text must match what is **recited**,
   including repetitions: Al-Hussary repeats a phrase in annahl78. To correct it later, edit the file.
7. Investigate every difference that is not caused by waqf.
