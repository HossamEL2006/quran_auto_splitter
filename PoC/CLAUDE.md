# Quran splitter: proof of concept

**Goal:** a general-purpose model that takes the audio of a Quran recitation and its text, and finds
where each phoneme starts and ends. It should stay independent of any single application. Possible uses:

- splitting by word, and generating Quran videos with subtitles
- highlighting each letter at the exact moment it is recited
- helping with memorization, like the Tarteel app
- tracking tajweed rules

**Current state:** no automatic splitter or model exists yet. The work so far is a small hand-labeled
dataset (reciter: Al-Hussary), with its labels checked against the text of the verse.

**Scope:** the Quranic text is always given, so this is an alignment problem. Building speech
recognition from scratch is not planned.

- Short term: use the labeled data to align audio with its phonemes
- Maybe: detect skipped or mispronounced letters

**Not decided yet:** the method. Don't assume a particular model or approach.

Detailed docs, read them when the task touches the topic:

- [docs/labeling.md](docs/labeling.md): dataset files, CSV columns, label vocabulary, how to add a track
- [docs/phonetic_pipeline.md](docs/phonetic_pipeline.md): how both transcripts are generated and compared, known gaps

## How it works

```
mp3 -> manual segmentation in Audacity (.aup3) -> <track>_phonemes.txt
    -> track_manager.py (step 2): phoneme_audios/*.mp3 + pre-filled .ods
    -> manual labeling in LibreOffice -> track_manager.py (step 3) -> <track>_phonemes.csv
    -> validate.py: CSV transcript vs. transcript derived from the Uthmani verse
```

## Layout

| Path | Role |
| --- | --- |
| `data/alhussary/alkawthar/` | **Current reference track** (basmalah + Al-Kawthar, 77 segments) |
| `validate.py` | **Current validation logic** (marimo notebook), for any track that has a CSV. Left column: track selection, the validation, the notes of the track (`notes.md`) and a button that saves everything as a PDF. Other columns: constants, text conversion, CSV reconstruction, diffs, PDF report |
| `video_validation.py` | Marimo notebook that colors the verse in sync with the audio and exports a video to `videos/` (see [docs/video_coloring.md](docs/video_coloring.md)) |
| `data/alhussary/annahl78/` | First track (An-Nahl 16:78, 103 segments) |
| `data/alhussary/alkafirun/` | Basmalah + Al-Kafirun, 149 segments. Labeled by Claude from the hints, **not validated yet** |
| `templates/phoneme_labels_template.ods` | Labeling sheet with a "Play" macro, used by `labeling_sheet.py` |
| `track_manager.py` | Marimo notebook that creates or reopens a track and goes through its steps: download, segmentation, labeling sheet, CSV export |
| `labeling_sheet.py` | Labeling sheet and CSV export logic used by `track_manager.py` |
| `../.claude/skills/label-phonemes/` | Skill that drafts the labels of a track from its hints and verse |
| `downloading.ipynb`, `yt_links/` | Download source audio with yt-dlp into `downloads/` |
| `kernel_matching.py` | Experiment (marimo notebook): slides clip spectrograms (fathah, madd-alif) over full tracks and plots the similarity curves |
| `spectograms.ipynb` | Mel-spectrogram exploration |
| `alhussary_annahl78.ipynb` | Original end-to-end notebook for annahl78, superseded by `track_manager.py` and `validate.py` |

`../notes/` holds the author's notes on hamzah spelling and the dagger alif.

## Commands

Python 3.13, managed with `uv`. `ffmpeg` must be on PATH. Run from `PoC/`:

```powershell
uv sync
uv run jupyter lab  # for the remaining .ipynb notebooks
```

Open the validation notebook. `--track` is optional, the track can also be chosen in the notebook:

```powershell
uv run marimo edit validate.py -- --track alhussary/alkawthar
```

Validate a track without modifying the notebook (the output goes to
the temp folder, and the diff is also printed in the terminal):

```powershell
$env:PYTHONIOENCODING = "utf-8"
uv run marimo export html validate.py -f -o $env:TEMP\validate.html -- --track alhussary/alkawthar
```

There is no test suite, linter config or CI. The check is `validate.py`; a successful run only
means that nothing crashed, so read the diff it prints.

**Expected diffs.** Anything beyond these is a regression or a labeling error:

- alkawthar: 3 replacements, each `[sokon]` vs. a vowel, all caused by waqf (stopping on a word)
- annahl78: 1 waqf replacement, and `م[sokon]` vs. `ع[fathah]` at row 55, where the ع is missing
  from the recording's segments (see that row's `additional_notes`). It also emits two warnings and
  "Missed sound م added back in".

## Things to know

- **Run everything from `PoC/`.** The `audio_path` values in a CSV are relative to its track folder.
- **Label names are schema, not typos to fix**: `sokon`, `non`, `7aa`, `3in`, `9af`,
  `prev_heared_letter_or_harakah`. They are also **case-sensitive**: `taa` is ت and `Taa` is ط.
- **Existing outputs are never overwritten**: `track_manager.py` refuses to generate the `.ods` or
  `.csv` if it exists. Never delete an `.ods` to regenerate it: it holds manual labels and is gitignored.
  Only `validation_report.pdf` can be replaced, after a confirmation in `validate.py`.
- **Keep `.ods` and `.csv` in sync.** A label fixed only in the CSV is lost at the next export.
- **Not in git**: `*.mp3`, `.aup3`, `data/**/*.ods`, `downloads/`. A fresh clone has labels but no audio.
- **`alhussary_annahl78.ipynb` has stale paths** (`data/alhussary/annahl78.mp3`); the files moved to
  `data/alhussary/annahl78/`.
- **Compare transcripts only after `normalize_arabic` (NFC)**, which puts the vowel before the shaddah.
  For debugging use `as_readable_string` and `print_readable_diff`, since raw diacritics are hard to read.
- **Printing Arabic from a script on Windows** fails with `UnicodeEncodeError` (cp1252) unless
  `PYTHONIOENCODING=utf-8` is set. Always pass `encoding="utf-8"` when opening files.
- Jupyter notebooks are committed with outputs, and `spectograms.ipynb` is about 19 MB. Don't read it whole;
  extract the cell sources.

## Conventions

- Commit messages: short, lowercase, imperative ("omit alif wasla from phonetic transcripts").
- Name Unicode characters as constants in the Constants column of `validate.py`; avoid inline code points.
- When an issue listed in the `notes.md` of a track is resolved, it is struck through and marked
  `[FIXED]` or `[IMPLEMENTED]`, not deleted.
- The labels, segment boundaries and Quranic text are the author's manual work. Report suspected
  errors instead of changing them silently, and never alter labels just to make the diff pass.
