import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(column=0, hide_code=True)
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Video validation

    Shows the verse and colors each letter and harakah at the moment it is recited, using the labels
    of the CSV. A wrong label or a wrong segment boundary becomes visible.

    Every rule and design decision is explained in `docs/video_coloring.md`.
    """)


@app.cell(hide_code=True)
def _(DEFAULT_SYLLABLE_MODE, SYLLABLE_MODES, mo):
    DATA_DIR = mo.notebook_dir() / "data"
    VIDEOS_DIR = mo.notebook_dir() / "videos"

    tracks = {
        f"{csv_path.parent.parent.name}/{csv_path.parent.name}": csv_path.parent
        for csv_path in sorted(DATA_DIR.glob("*/*/*_phonemes.csv"))
        if csv_path.name == f"{csv_path.parent.name}_phonemes.csv"
    }

    # `marimo edit video_validation.py -- --track <reciter>/<track> --mode <mode>` opens a track
    # directly. The modes are explained in the Constants column
    cli_track = mo.cli_args().get("track")

    track_dropdown = mo.ui.dropdown(
        options=tracks,
        value=cli_track if cli_track in tracks else None,
        label="Track",
    )
    cli_mode = mo.cli_args().get("mode")
    mode_dropdown = mo.ui.dropdown(
        options={description: name for name, description in SYLLABLE_MODES.items()},
        value=SYLLABLE_MODES[cli_mode or DEFAULT_SYLLABLE_MODE],
        label="Syllable mode",
    )
    mo.vstack([track_dropdown, mode_dropdown])
    return VIDEOS_DIR, mode_dropdown, track_dropdown


@app.cell(hide_code=True)
def _(VIDEOS_DIR, mo, mode_dropdown, track_dropdown):
    mo.stop(track_dropdown.value is None, mo.md("Choose a track to start."))

    track_dir = track_dropdown.value
    csv_file = track_dir / f"{track_dir.name}_phonemes.csv"
    audio_file = track_dir / f"{track_dir.name}.mp3"
    verse_file = track_dir / f"{track_dir.name}_uthmani_transcript.txt"
    video_file = (
        VIDEOS_DIR / f"{track_dir.parent.name}_{track_dir.name}_{mode_dropdown.value}.mp4"
    )

    mo.stop(
        not verse_file.exists(),
        mo.md(f"`{verse_file.name}` is missing. Open the track in `validate.py` to create it."),
    )
    verse = verse_file.read_text(encoding="utf-8").strip()
    return audio_file, csv_file, verse, video_file


@app.cell(hide_code=True)
def _(
    MADD_APART,
    apply_syllable_mode,
    build_timeline,
    check_sounds,
    color_unwritten_madd,
    compute_slots,
    csv_file,
    mode_dropdown,
    read_rows,
    rows_to_sounds,
    verse,
    verse_to_phonetic,
):
    phonetic = verse_to_phonetic(verse)
    rows = read_rows(csv_file)
    sounds = rows_to_sounds(rows)
    check_sounds(sounds, csv_file)

    syllable_mode = mode_dropdown.value
    slots = apply_syllable_mode(syllable_mode, rows, sounds, compute_slots(rows, sounds))
    timeline, problems = build_timeline(verse, phonetic, sounds, slots)
    if syllable_mode == MADD_APART:
        color_unwritten_madd(timeline)
    return problems, rows, syllable_mode, timeline


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Preview
    """)


@app.cell(hide_code=True)
def _(SWEEP, layout_verse, mo, rows, syllable_mode, timeline, verse):
    pages = layout_verse(verse, timeline, has_single_edge=syllable_mode == SWEEP)
    preview_time = mo.ui.slider(
        start=0,
        stop=round(rows[-1]["end"], 2),
        step=0.02,
        value=0,
        label="Time (s)",
        show_value=True,
        full_width=True,
    )
    preview_time
    return pages, preview_time


@app.cell(hide_code=True)
def _(frame_to_png, mo, pages, preview_time):
    mo.image(frame_to_png(pages, preview_time.value))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Video
    """)


@app.cell(hide_code=True)
def _(mo):
    render_button = mo.ui.run_button(label="Generate the video")
    render_button
    return (render_button,)


@app.cell(hide_code=True)
def _(audio_file, mo, pages, render_button, render_video, video_file):
    # `-- --track <reciter>/<track> --render true` generates the video without opening the notebook
    if render_button.value or mo.cli_args().get("render"):
        mo.stop(not audio_file.exists(), mo.md(f"`{audio_file.name}` is missing."))
        render_video(pages, audio_file, video_file)

    mo.video(video_file.read_bytes(), controls=True) if video_file.exists() else mo.md(
        "No video yet for this track."
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Conflicts

    Places where the CSV and the verse disagree. The video is still generated: the last column says
    what was done.
    """)


@app.cell(hide_code=True)
def _(mo, problems):
    for _problem in problems:
        print(" | ".join(str(value) for value in _problem.values()))
    mo.ui.table(problems, selection=None) if problems else mo.md("No conflicts.")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Timeline

    One line per written character, in the order of the verse.
    """)


@app.cell(hide_code=True)
def _(mo, timeline, timeline_table, verse):
    mo.ui.table(timeline_table(verse, timeline), selection=None, page_size=20)


@app.cell(column=1, hide_code=True)
def _(mo):
    mo.md(r"""
    # Constants

    Everything that can be adjusted.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Coloring rules
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Syllable modes

    A **syllable** is a consonant followed by its vowel: a harakah, or a madd. The mode decides how the
    signs of one syllable share its time. Example, نَّآ in إِنَّآ (alkawthar), where the "n" is held from 8.01
    to 9.00 s and the long "a" lasts from 9.00 to 10.58 s:

    | Mode | نّ | ــَ | آ | What you see |
    | --- | --- | --- | --- | --- |
    | `one_by_one` | 8.01 - 9.00 | 9.00 - 9.20 | 9.20 - 10.58 | The consonant, then the harakah, then the madd letter |
    | `together` | 8.01 - 10.58 | 8.01 - 10.58 | 8.01 - 10.58 | All start and finish together, each with its own moving edge |
    | `madd_apart` | 8.01 - 9.00 | 8.01 - 9.00 | 9.00 - 10.58 | The madd letter is its own syllable. The consonant and its harakah fill together before it |
    | `sweep` | first | with the ن | last | A single edge crosses the whole syllable from right to left, from 8.01 to 10.58 |

    - In `sweep`, the speed of the edge is constant. The moment it reaches the آ depends on the width of the
      letters, not on the moment the "a" starts.
    - Without a madd (بِ), `madd_apart` and `together` are identical.
    - In `madd_apart`, if the madd has no letter of its own (ٱللَّهِ), the harakah takes its place: ل fills
      during the "l", then the fathah during the long "a".

    ### Combinations with `SPLIT_TANWIN`

    The "n" of a tanwin comes after the syllable. Example, لٌ in رَجُلٌ, pronounced "lu" then "n":

    | Mode | `SPLIT_TANWIN = True` | `SPLIT_TANWIN = False` |
    | --- | --- | --- |
    | `one_by_one` | ل during "l", first half of ــٌ during "u", second half during "n" | ل during "l", then the whole ــٌ during "un" |
    | `together` | ل and the first half during "lu", second half during "n" | ل during "lu", the whole ــٌ during "lun" |
    | `madd_apart` | Same as `together` | Same as `together` |
    | `sweep` | One edge crosses ل and the first half during "lu", then the second half during "n" | ل during "lu", the whole ــٌ during "lun", each with its own edge |

    ### What never changes

    - Silent letters are grey.
    - During a `silence (shaddah)`, the shaddah is colored alone.
    - A letter with a sukun is not part of a syllable: it fills with its sukun, after the syllable before it.
    - `MAX_SHORT_PART_OF_MADD` is only used by `one_by_one`.
    """)


@app.cell
def _():
    ONE_BY_ONE = "one_by_one"
    TOGETHER = "together"
    MADD_APART = "madd_apart"
    SWEEP = "sweep"

    SYLLABLE_MODES = {
        ONE_BY_ONE: "One by one: consonant, then harakah, then madd letter",
        TOGETHER: "Together: the whole syllable starts and finishes at once",
        MADD_APART: "Madd apart: consonant with its harakah, then the madd letter",
        SWEEP: "Sweep: a single edge crosses the syllable",
    }
    # The mode selected when the notebook opens
    DEFAULT_SYLLABLE_MODE = MADD_APART
    return DEFAULT_SYLLABLE_MODE, MADD_APART, ONE_BY_ONE, SWEEP, SYLLABLE_MODES


@app.cell
def _():
    # True: the first stroke of a tanwin is colored during the vowel, the second during the "n".
    # False: the whole tanwin is colored progressively during both sounds.
    SPLIT_TANWIN = True

    # A gap between two rows up to this long (in seconds) is given to the next sound.
    # During a longer one, nothing moves.
    MAX_SHORT_GAP = 0.2

    # Long vowel written with two signs (ــِي): the short harakah takes the duration of a typical
    # short vowel, but never more than this share of the sound.
    MAX_SHORT_PART_OF_MADD = 0.4

    # Typical durations in seconds, only used if the track has no row to measure them from.
    DEFAULT_CONSONANT_DURATION = 0.12
    DEFAULT_VOWEL_DURATION = 0.2
    return (
        DEFAULT_CONSONANT_DURATION,
        DEFAULT_VOWEL_DURATION,
        MAX_SHORT_GAP,
        MAX_SHORT_PART_OF_MADD,
        SPLIT_TANWIN,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Appearance
    """)


@app.cell
def _():
    # Colors are (red, green, blue), from 0 to 1
    BACKGROUND_COLOR = (0.06, 0.07, 0.10)
    UPCOMING_COLOR = (0.95, 0.95, 0.95)
    RECITED_COLOR = (0.20, 0.80, 0.45)
    SILENT_COLOR = (0.38, 0.40, 0.45)

    FONT_PATH = "C:/Windows/Fonts/NotoNaskhArabic-Regular.ttf"
    # All sizes are in pixels
    FONT_SIZE = 130
    LINE_HEIGHT = 230
    SIDE_MARGIN = 120
    # Moves the text down inside its line: Arabic has more ink above the baseline than below
    BASELINE_POSITION = 0.62
    MAX_LINES_PER_PAGE = 4
    # Precision used to give the lines similar lengths
    LINE_BALANCE_STEP = 10

    # Seconds a page stays on screen after its last sound, if the next one has not started yet
    PAGE_HOLD = 0.4
    return (
        BACKGROUND_COLOR,
        BASELINE_POSITION,
        FONT_PATH,
        FONT_SIZE,
        LINE_BALANCE_STEP,
        LINE_HEIGHT,
        MAX_LINES_PER_PAGE,
        PAGE_HOLD,
        RECITED_COLOR,
        SIDE_MARGIN,
        SILENT_COLOR,
        UPCOMING_COLOR,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Video
    """)


@app.cell
def _():
    VIDEO_WIDTH = 1920
    VIDEO_HEIGHT = 1080
    FPS = 60
    # Seconds added to every label. Increase it if the colors come before the sound.
    LABEL_OFFSET = 0.0
    # x264 quality: lower is better and heavier
    VIDEO_CRF = 18
    VIDEO_PRESET = "veryfast"
    AUDIO_BITRATE = "192k"
    return (
        AUDIO_BITRATE,
        FPS,
        LABEL_OFFSET,
        VIDEO_CRF,
        VIDEO_HEIGHT,
        VIDEO_PRESET,
        VIDEO_WIDTH,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Imported from `validate.py`

    `validate.py` is a notebook, so its functions and constants are obtained by running it. It is not
    modified.
    """)


@app.cell
def _():
    import csv
    import io
    import math
    import re
    import statistics
    import subprocess
    import types
    import unicodedata
    from dataclasses import dataclass, field

    import cairo
    import uharfbuzz as hb
    from rapidfuzz.distance import Levenshtein

    from validate import app as validate_app

    return (
        Levenshtein,
        cairo,
        csv,
        dataclass,
        field,
        hb,
        io,
        math,
        re,
        statistics,
        subprocess,
        types,
        unicodedata,
        validate_app,
    )


@app.cell
async def _(validate_app):
    validate = (await validate_app.embed()).defs

    LETTERS = validate["LETTERS"]
    HARAKAT = validate["HARAKAT"]
    HARAKAH_OF_MADD_LETTER = validate["HARAKAH_OF_MADD_LETTER"]
    MADD_LETTERS = validate["MADD_LETTERS"]
    SILENCE_SHADDAH_CSV = validate["SILENCE_SHADDAH_CSV"]
    SHADDAH = validate["SHADDAH"]
    SOKON = validate["SOKON"]
    IQLAB_MIM = validate["IQLAB_MIM"]
    TATWEEL = validate["TATWEEL"]
    DAGGER_ALIF = validate["DAGGER_ALIF"]
    HAMZA_ABOVE_LINE = validate["HAMZA_ABOVE_LINE"]
    HAMZA_BELOW_LINE = validate["HAMZA_BELOW_LINE"]
    FATHATAN = validate["FATHATAN"]
    DAMMATAN = validate["DAMMATAN"]
    KASRATAN = validate["KASRATAN"]
    as_readable_string = validate["as_readable_string"]
    normalize_arabic = validate["normalize_arabic"]
    compatible_sounds = validate["compatible_sounds"]
    phonemes_to_phonetic_transcript = validate["phonemes_to_phonetic_transcript"]
    return (
        DAGGER_ALIF,
        DAMMATAN,
        FATHATAN,
        HAMZA_ABOVE_LINE,
        HAMZA_BELOW_LINE,
        HARAKAH_OF_MADD_LETTER,
        HARAKAT,
        IQLAB_MIM,
        KASRATAN,
        LETTERS,
        MADD_LETTERS,
        SHADDAH,
        SILENCE_SHADDAH_CSV,
        SOKON,
        TATWEEL,
        as_readable_string,
        compatible_sounds,
        normalize_arabic,
        phonemes_to_phonetic_transcript,
        validate,
    )


@app.cell
def _(
    DAGGER_ALIF,
    DAMMATAN,
    FATHATAN,
    HAMZA_ABOVE_LINE,
    HAMZA_BELOW_LINE,
    HARAKAT,
    KASRATAN,
    SHADDAH,
    TATWEEL,
):
    SHADDAH_SOKON_CSV = "sokon (shaddah)"
    MADDAH_SIGN = "\u0653"  # ٓ

    SHORT_VOWELS = {HARAKAT["fathah"], HARAKAT["dammah"], HARAKAT["kasrah"]}
    TANWIN = {FATHATAN, DAMMATAN, KASRATAN}

    # If one of these signs is dropped by the conversion, it is still part of the sound of its letter
    SIGNS_COLORED_WITH_THEIR_LETTER = {
        SHADDAH,
        MADDAH_SIGN,
        DAGGER_ALIF,
        HAMZA_ABOVE_LINE,
        HAMZA_BELOW_LINE,
        TATWEEL,
    }
    return (
        SHADDAH_SOKON_CSV,
        SHORT_VOWELS,
        SIGNS_COLORED_WITH_THEIR_LETTER,
        TANWIN,
    )


@app.cell(column=2, hide_code=True)
def _(mo):
    mo.md(r"""
    # Step 1: verse to phonetic, with positions

    The conversion functions of `validate.py` are run on a `TrackedText`: a string in which every
    character remembers which characters of the verse it comes from.
    """)


@app.cell
def _(Levenshtein, SHADDAH, re):
    class TrackedText(str):
        """A string where `origins[i]` holds the verse positions that character `i` comes from."""

        def __new__(cls, text, origins):
            assert len(text) == len(origins)
            tracked = super().__new__(cls, text)
            tracked.origins = list(origins)
            return tracked

        def replace(self, old, new, count=-1):
            return tracked_sub(re.escape(old), lambda match: new, self, max(count, 0))

        def strip(self, chars=None):
            start = len(self) - len(str(self).lstrip(chars))
            stripped = str(self).strip(chars)
            return TrackedText(stripped, self.origins[start : start + len(stripped)])

    def tracked_sub(pattern, replacement, text, count=0):
        """Same as `re.sub`, but keeps the origins."""
        result, origins, position = "", [], 0
        for number, match in enumerate(re.finditer(pattern, text)):
            if count and number >= count:
                break
            start, end = match.span()
            new = replacement(match) if callable(replacement) else match.expand(replacement)
            result += str(text)[position:start] + new
            origins += text.origins[position:start]
            origins += replacement_origins(match.group(0), text.origins[start:end], new)
            position = end
        return TrackedText(result + str(text)[position:], origins + text.origins[position:])

    def replacement_origins(old, old_origins, new):
        """Decide where each character of `new` comes from, when `old` is replaced by it."""
        origins = [None] * len(new)

        # Characters present on both sides keep their origin. The strings are compared from the end,
        # because when two identical letters merge, the second one is the one that is pronounced.
        kept = []
        for tag, i1, i2, j1, _ in Levenshtein.opcodes(old[::-1], new[::-1]):
            if tag == "equal":
                kept += [
                    (len(old) - 1 - i, len(new) - 1 - (j1 + i - i1)) for i in range(i1, i2)
                ]
        kept.sort()

        previous_old, previous_new = -1, -1
        for old_index, new_index in [*kept, (len(old), len(new))]:
            replaced = old_origins[previous_old + 1 : old_index]
            added = range(previous_new + 1, new_index)
            if replaced and len(added) > len(replaced):
                # one sign became several sounds (tanwin)
                for j in added:
                    origins[j] = replaced[0]
            elif replaced and added:
                for j, origin in zip(added, replaced):
                    origins[j] = origin
                # several signs became one sound: the last one takes all the remaining origins
                origins[added[-1]] = merge_origins(replaced[len(added) - 1 :])
            if new_index < len(new):
                origins[new_index] = old_origins[old_index]
            previous_old, previous_new = old_index, new_index

        # A character added from nothing borrows the origin of the one before it, but not of a shaddah
        for j, origin in enumerate(origins):
            if origin is None:
                donors = [i for i in range(j) if new[i] != SHADDAH]
                origins[j] = origins[donors[-1]] if donors else ()
        return origins

    def merge_origins(groups):
        return tuple(sorted({position for group in groups for position in group}))

    return TrackedText, merge_origins, tracked_sub


@app.cell
def _(TrackedText, merge_origins, re, unicodedata):
    def tracked_nfc(text):
        """Same as NFC normalization, but keeps the origins."""
        result, origins = "", []
        for match in re.finditer(r"(?s).[\u064b-\u065f\u0670]*", str(text)):
            old = match.group(0)
            available = list(zip(old, text.origins[match.start() : match.end()]))
            new = unicodedata.normalize("NFC", old)
            for char in new:
                exact = [item for item in available if item[0] == char]
                # a composed character comes from all its components
                sources = exact[:1] or [
                    item
                    for item in available
                    if item[0] in unicodedata.normalize("NFD", char)
                ]
                for source in sources:
                    available.remove(source)
                origins.append(merge_origins(source[1] for source in sources))
            result += new
        return TrackedText(result, origins)

    return (tracked_nfc,)


@app.cell
def _(re, tracked_nfc, tracked_sub, types, validate):
    class TrackedPattern:
        def __init__(self, pattern):
            self.pattern = pattern

        def sub(self, replacement, text):
            return tracked_sub(self.pattern, replacement, text)

    def with_tracking(function):
        """Copy a function of `validate.py`, replacing the text tools it uses by the tracked ones."""
        tools = {
            "re": types.SimpleNamespace(sub=tracked_sub, escape=re.escape),
            "unicodedata": types.SimpleNamespace(normalize=lambda form, text: tracked_nfc(text)),
        }
        for name in ("SHAMSIYA_RE", "QAMARIYA_RE"):
            tools[name] = TrackedPattern(validate[name])
        return types.FunctionType(
            function.__code__,
            {**function.__globals__, **tools},
            function.__name__,
            function.__defaults__,
            function.__closure__,
        )

    return (with_tracking,)


@app.cell
def _(TrackedText, normalize_arabic, tracked_nfc, validate, with_tracking):
    def verse_to_phonetic(verse):
        to_imlaei = validate["uthmani_to_imlaei"]
        to_phonetic = validate["imlaei_to_phonetic_transcript"]

        tracked = TrackedText(verse, [(i,) for i in range(len(verse))])
        tracked = with_tracking(to_imlaei)(tracked, keep_alif_wasla=True)
        tracked = tracked_nfc(with_tracking(to_phonetic)(tracked))

        expected = normalize_arabic(to_phonetic(to_imlaei(verse, keep_alif_wasla=True)))
        if str(tracked) != expected:
            raise ValueError("The tracked conversion differs from the one of validate.py")
        return tracked

    return (verse_to_phonetic,)


@app.cell(column=3, hide_code=True)
def _(mo):
    mo.md(r"""
    # Step 2: CSV rows to sounds, with times
    """)


@app.cell
def _(LABEL_OFFSET, LETTERS, csv, dataclass, validate):
    @dataclass
    class Sound:
        char: str
        row: int  # index in `rows`
        kind: str  # "consonant", "vowel", "long vowel", or "mark" (sukun or shaddah)

    def read_rows(path):
        with open(path, newline="", encoding="utf-8") as file:
            return [
                {
                    "id": row["phoneme_id"],
                    "start": float(row["start_time"]) + LABEL_OFFSET,
                    "end": float(row["end_time"]) + LABEL_OFFSET,
                    "letter": LETTERS.get(row["letter"].strip()),
                    "harakah": row["harakah"].strip(),
                    "madd": LETTERS.get(row["madd"].strip()),
                    "before": neighbor_sound(row["prev_heared_letter_or_harakah"]),
                    "after": neighbor_sound(row["next_heared_letter_or_harakah"]),
                }
                for row in csv.DictReader(file)
            ]

    def neighbor_sound(label):
        label = label.strip()
        return LETTERS.get(label) or validate["HARAKAT_CSV"].get(label)

    return Sound, read_rows


@app.cell
def _(
    HARAKAH_OF_MADD_LETTER,
    HARAKAT,
    LETTERS,
    SHADDAH,
    SHADDAH_SOKON_CSV,
    SHORT_VOWELS,
    SILENCE_SHADDAH_CSV,
    SOKON,
    Sound,
    compatible_sounds,
    normalize_arabic,
    phonemes_to_phonetic_transcript,
):
    def rows_to_sounds(rows):
        """Same transcript as `phonemes_to_phonetic_transcript`, but each sound knows its row."""
        sounds = []
        shaddah_row = None  # row of a shaddah that is written after the next vowel
        last_sound, expected_next = None, None

        for index, row in enumerate(rows):
            if row["harakah"] == SILENCE_SHADDAH_CSV:
                shaddah_row = index
                continue

            is_held_shaddah = row["harakah"] == SHADDAH_SOKON_CSV
            harakah = SHADDAH if is_held_shaddah else HARAKAT.get(row["harakah"])
            first_sound = row["letter"] or harakah or row["madd"]

            for missed in missed_sounds(first_sound, last_sound, expected_next, row["before"]):
                kind = "vowel" if missed in SHORT_VOWELS else "consonant"
                sounds.append(Sound(missed, index, kind))
                if kind == "consonant" and first_sound in LETTERS.values():
                    sounds.append(Sound(SOKON, index, "mark"))
            last_sound, expected_next = row["madd"] or harakah or row["letter"], row["after"]

            if row["letter"]:
                sounds.append(Sound(row["letter"], index, "consonant"))
            if is_held_shaddah:
                shaddah_row = index
            elif harakah == SOKON:
                sounds.append(Sound(SOKON, index, "mark"))
            elif harakah or row["madd"]:
                vowel = harakah or HARAKAH_OF_MADD_LETTER[row["madd"]]
                sounds.append(Sound(vowel, index, "vowel"))
                if shaddah_row is not None:
                    sounds.append(Sound(SHADDAH, shaddah_row, "mark"))
                    shaddah_row = None
                if row["madd"]:
                    sounds.append(Sound(row["madd"], index, "long vowel"))
        return sounds

    def missed_sounds(first_sound, last_sound, expected_next, before):
        """Sounds without a row, known only from the neighboring sounds of the rows around them."""
        missed = []
        if expected_next and not compatible_sounds(first_sound, expected_next):
            missed.append(expected_next)
        if last_sound and before and not compatible_sounds(last_sound, before):
            if not missed or not compatible_sounds(missed[0], before):
                missed.append(before)
        return missed

    def check_sounds(sounds, path):
        text = "".join(sound.char for sound in sounds)
        if text != normalize_arabic(phonemes_to_phonetic_transcript(path)):
            raise ValueError("The sounds differ from the transcript made by validate.py")

    return check_sounds, rows_to_sounds


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Time of each sound
    """)


@app.cell
def _(
    DEFAULT_CONSONANT_DURATION,
    DEFAULT_VOWEL_DURATION,
    HARAKAT,
    MADD_APART,
    MAX_SHORT_GAP,
    MAX_SHORT_PART_OF_MADD,
    ONE_BY_ONE,
    SHADDAH,
    SHORT_VOWELS,
    SILENCE_SHADDAH_CSV,
    statistics,
):
    def typical_durations(rows):
        """Median duration of the consonants and short vowels that have a row of their own."""
        consonants, vowels = [], []
        for row, next_row in zip(rows, rows[1:]):
            is_vowel_alone = HARAKAT.get(next_row["harakah"]) in SHORT_VOWELS and not (
                next_row["letter"] or next_row["madd"]
            )
            if row["letter"] and not (row["harakah"] or row["madd"]) and is_vowel_alone:
                consonants.append(row["end"] - row["start"])
                vowels.append(next_row["end"] - next_row["start"])
        if not consonants:
            return DEFAULT_CONSONANT_DURATION, DEFAULT_VOWEL_DURATION
        return statistics.median(consonants), statistics.median(vowels)

    def compute_slots(rows, sounds):
        """Return the (start, end) time of each sound."""
        consonant_duration, vowel_duration = typical_durations(rows)
        typical = {"consonant": consonant_duration, "vowel": vowel_duration}
        slots = [None] * len(sounds)

        for index, row in enumerate(rows):
            start, end = row["start"], row["end"]
            in_row = [i for i, sound in enumerate(sounds) if sound.row == index]
            # the sounds that follow each other. The marks last for the whole row
            in_sequence = [i for i in in_row if sounds[i].kind != "mark"]
            weights = [typical.get(sounds[i].kind, 0) for i in in_sequence]

            if in_sequence and sounds[in_sequence[-1]].kind == "long vowel":
                short_part = min(sum(weights), MAX_SHORT_PART_OF_MADD * (end - start))
                scale = short_part / sum(weights)
                weights = [weight * scale for weight in weights]
                weights[-1] = (end - start) - short_part

            time = start
            for i, weight in zip(in_sequence, weights):
                duration = (end - start) * weight / sum(weights)
                slots[i] = (time, time + duration)
                time += duration

            first_start = start
            if index > 0:
                gap = start - rows[index - 1]["end"]
                if gap <= MAX_SHORT_GAP:
                    first_start = rows[index - 1]["end"]
            if in_sequence:
                slots[in_sequence[0]] = (first_start, slots[in_sequence[0]][1])
            for i in in_row:
                if sounds[i].kind == "mark":
                    slots[i] = (first_start, end)
        return slots

    def apply_syllable_mode(mode, rows, sounds, slots):
        """Change the times of the sounds that form a syllable: a consonant, then its vowel."""
        if mode == ONE_BY_ONE:
            return slots
        slots = list(slots)
        for first, (sound, next_sound) in enumerate(zip(sounds, sounds[1:])):
            if sound.kind != "consonant" or next_sound.kind != "vowel":
                continue
            syllable, long_vowel = [first, first + 1], None
            for i in range(first + 2, min(first + 4, len(sounds))):
                if sounds[i].char == SHADDAH:
                    # during a "silence (shaddah)", the shaddah stays alone
                    if rows[sounds[i].row]["harakah"] != SILENCE_SHADDAH_CSV:
                        syllable.append(i)
                elif sounds[i].kind == "long vowel":
                    long_vowel = i
                else:
                    break

            if long_vowel is not None and mode == MADD_APART:
                # the madd letter takes all the long vowel, the harakah joins the consonant
                slots[long_vowel] = (slots[first + 1][0], slots[long_vowel][1])
                slots[first + 1] = slots[first]
            elif long_vowel is not None:
                syllable.append(long_vowel)

            whole = (min(slots[i][0] for i in syllable), max(slots[i][1] for i in syllable))
            for i in syllable:
                slots[i] = whole
        return slots

    return apply_syllable_mode, compute_slots


@app.cell(column=4, hide_code=True)
def _(mo):
    mo.md(r"""
    # Step 3: match the written characters with the sounds
    """)


@app.cell
def _(dataclass, field):
    @dataclass
    class WrittenChar:
        # (start, end, phonetic character of the verse, row index)
        times: list = field(default_factory=list)
        reason: str = ""  # why it is silent, or which rule colored it

    return (WrittenChar,)


@app.cell
def _(
    Levenshtein,
    WrittenChar,
    as_readable_string,
    color_dropped_signs,
    color_iqlab_mim,
):
    def build_timeline(verse, phonetic, sounds, slots):
        timeline = [WrittenChar() for _ in verse]
        problems = []
        heard = "".join(sound.char for sound in sounds)

        def report(phonetic_index, written, recited, action, row):
            positions = phonetic.origins[phonetic_index] if phonetic_index is not None else ()
            word = word_at(verse, positions[0]) if positions else ""
            problems.append(
                {
                    "word": word,
                    "CSV row": row,
                    "written": as_readable_string(written),
                    "recited": as_readable_string(recited),
                    "action": action,
                }
            )

        for tag, i1, i2, j1, j2 in Levenshtein.opcodes(str(phonetic), heard):
            if tag in ("equal", "replace"):
                for i, j in zip(range(i1, i2), range(j1, j2)):
                    for position in phonetic.origins[i]:
                        timeline[position].times.append((*slots[j], phonetic[i], sounds[j].row))
                    if tag == "replace":
                        row_id = sounds[j].row + 1
                        report(i, phonetic[i], heard[j], "colored during the recited sound", row_id)
            elif tag == "delete":
                for i in range(i1, i2):
                    report(i, phonetic[i], "", "no sound: grey if nothing else colors it", "")
                    for position in phonetic.origins[i]:
                        timeline[position].reason = "not labeled in the CSV"
            else:
                for j in range(j1, j2):
                    previous = i1 - 1 if i1 else None
                    report(previous, "", heard[j], "not written: ignored", sounds[j].row + 1)

        converted = {position for origin in phonetic.origins for position in origin}
        color_iqlab_mim(verse, timeline)
        color_dropped_signs(verse, timeline, converted)

        for written in timeline:
            if written.times and written.reason == "not labeled in the CSV":
                written.reason = ""
            if not written.times and not written.reason:
                written.reason = "silent"
        return timeline, problems

    def word_at(verse, position):
        start = verse.rfind(" ", 0, position) + 1
        end = verse.find(" ", position)
        return verse[start : end if end != -1 else None]

    return build_timeline, word_at


@app.cell
def _(
    IQLAB_MIM,
    LETTERS,
    MADD_LETTERS,
    SHORT_VOWELS,
    SIGNS_COLORED_WITH_THEIR_LETTER,
    SOKON,
    unicodedata,
):
    def color_iqlab_mim(verse, timeline):
        """Give the "m" sound to the small mim instead of the ن or the tanwin before it."""
        for position, char in enumerate(verse):
            if char == IQLAB_MIM and position > 0:
                before = timeline[position - 1]
                is_mim = [time[2] in (LETTERS["mim"], SOKON) for time in before.times]
                timeline[position].times = [t for t, mim in zip(before.times, is_mim) if mim]
                before.times = [t for t, mim in zip(before.times, is_mim) if not mim]
                timeline[position].reason = "iqlab"

    def color_unwritten_madd(timeline):
        """If a harakah also stands for a madd without a letter (ٱللَّهِ), color it during the madd."""
        madd_letters = {LETTERS[name] for name in MADD_LETTERS}
        for written in timeline:
            madd_times = [time for time in written.times if time[2] in madd_letters]
            if madd_times and any(time[2] in SHORT_VOWELS for time in written.times):
                written.times = madd_times

    def color_dropped_signs(verse, timeline, converted):
        """Color the signs that the conversion dropped, but that belong to the sound of a letter."""
        for position, char in enumerate(verse):
            if char in SIGNS_COLORED_WITH_THEIR_LETTER and position not in converted:
                base = position - 1
                while base > 0 and unicodedata.combining(verse[base]):
                    base -= 1
                timeline[position].times = list(timeline[base].times)
                timeline[position].reason = "colored with its letter"

    return color_dropped_signs, color_iqlab_mim, color_unwritten_madd


@app.cell
def _(as_readable_string, word_at):
    def merge_times(times):
        """Sort the times of a character and join the ones that touch or overlap."""
        merged = []
        for start, end in sorted((time[0], time[1]) for time in times):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        return [tuple(interval) for interval in merged]

    def progress(intervals, time):
        """Share of the intervals already elapsed at `time`, from 0 to 1."""
        total = sum(end - start for start, end in intervals)
        elapsed = sum(min(max(time - start, 0), end - start) for start, end in intervals)
        return elapsed / total if total else 0

    def timeline_table(verse, timeline):
        return [
            {
                "position": position,
                "word": word_at(verse, position),
                "character": as_readable_string(char),
                "color": "yes" if written.times else "grey",
                "times (s)": ", ".join(
                    f"{start:.2f} - {end:.2f}" for start, end in merge_times(written.times)
                ),
                "CSV rows": ", ".join(str(row + 1) for row in sorted({t[3] for t in written.times})),
                "note": written.reason,
            }
            for position, (char, written) in enumerate(zip(verse, timeline))
            if char != " "
        ]

    return merge_times, progress, timeline_table


@app.cell(column=5, hide_code=True)
def _(mo):
    mo.md(r"""
    # Step 4: draw the verse
    """)


@app.cell
def _(dataclass):
    @dataclass
    class Piece:
        """A shape that is colored on its own: a letter, a harakah, or one stroke of a tanwin."""

        contours: list
        left: float
        right: float
        intervals: list  # empty if silent
        # (left, right) limits crossed by the moving edge. By default, those of the piece
        path: tuple = None

    @dataclass
    class Page:
        pieces: list
        first_sound: float
        last_sound: float
        start: float = 0.0

    return Page, Piece


@app.cell
def _(FONT_PATH, FONT_SIZE, hb):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(FONT_PATH)))
    font_scale = FONT_SIZE / font.face.upem

    def shape_word(word):
        """Return the glyphs of a word, each with the index of the character it draws."""

        def shape(features):
            buffer = hb.Buffer()
            buffer.add_str(word)
            buffer.direction, buffer.script, buffer.language = "rtl", "Arab", "ar"
            buffer.cluster_level = hb.BufferClusterLevel.CHARACTERS
            hb.shape(font, buffer, features)
            return buffer

        buffer = shape({})
        drawn = {info.cluster for info in buffer.glyph_infos}
        merged = [i for i in range(len(word)) if i not in drawn]
        if merged:
            # the font merged two signs (shaddah + kasrah): forbid it, but only for these signs
            buffer = shape({"ccmp": [(i - 1, i + 1, False) for i in merged]})
        return buffer

    def glyph_contours(glyph, x, y):
        contours, last = [], [(0, 0)]

        def point(px, py):
            return x + px * font_scale, y - py * font_scale

        def add(name, *points):
            contours[-1].append((name, [value for p in points for value in p]))
            last[0] = points[-1]

        def move_to(px, py, _):
            contours.append([])
            add("move_to", point(px, py))

        def quadratic_to(cx, cy, px, py, _):
            # cairo only draws cubic curves
            start, control, end = last[0], point(cx, cy), point(px, py)
            add(
                "curve_to",
                tuple(s + 2 / 3 * (c - s) for s, c in zip(start, control)),
                tuple(e + 2 / 3 * (c - e) for e, c in zip(end, control)),
                end,
            )

        draw = hb.DrawFuncs()
        draw.set_move_to_func(move_to)
        draw.set_line_to_func(lambda px, py, _: add("line_to", point(px, py)))
        draw.set_quadratic_to_func(quadratic_to)
        draw.set_cubic_to_func(
            lambda ax, ay, bx, by, px, py, _: add(
                "curve_to", point(ax, ay), point(bx, by), point(px, py)
            )
        )
        draw.set_close_path_func(lambda _: contours[-1].append(("close_path", [])))
        font.draw_glyph(glyph, draw, None)
        return contours

    return font, font_scale, glyph_contours, shape_word


@app.cell
def _(
    BASELINE_POSITION,
    LINE_BALANCE_STEP,
    LINE_HEIGHT,
    MAX_LINES_PER_PAGE,
    PAGE_HOLD,
    Page,
    SIDE_MARGIN,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    font,
    font_scale,
    glyph_contours,
    make_pieces,
    math,
    re,
    shape_word,
):
    def layout_verse(verse, timeline, has_single_edge=False):
        """Place the words on lines and pages, and return the pages with their pieces."""
        words = []
        for match in re.finditer(r"\S+", verse):
            buffer = shape_word(match.group(0))
            width = sum(position.x_advance for position in buffer.glyph_positions) * font_scale
            words.append((match.start(), buffer, width))
        space = font.get_glyph_h_advance(font.get_nominal_glyph(ord(" "))) * font_scale

        # The narrowest width that needs no extra line gives lines of similar lengths
        width = VIDEO_WIDTH - 2 * SIDE_MARGIN
        lines = break_lines(words, space, width)
        widest_word = max(word[2] for word in words)
        while width - LINE_BALANCE_STEP >= widest_word:
            width -= LINE_BALANCE_STEP
            narrower = break_lines(words, space, width)
            if len(narrower) > len(lines):
                break
            lines = narrower

        pages = []
        page_count = math.ceil(len(lines) / MAX_LINES_PER_PAGE)
        for number in range(page_count):
            first = number * len(lines) // page_count
            last = (number + 1) * len(lines) // page_count
            page_lines = lines[first:last]
            top = (VIDEO_HEIGHT - LINE_HEIGHT * len(page_lines)) / 2
            pieces = []
            for line_number, line in enumerate(page_lines):
                baseline = top + LINE_HEIGHT * (line_number + BASELINE_POSITION)
                pieces += place_line(line, space, baseline, verse, timeline)
            if has_single_edge:
                share_edges(pieces)
            times = [time for piece in pieces for interval in piece.intervals for time in interval]
            pages.append(Page(pieces, min(times, default=0), max(times, default=0)))

        for previous, page in zip(pages, pages[1:]):
            page.start = min(previous.last_sound + PAGE_HOLD, page.first_sound)
        return pages

    def share_edges(pieces):
        """Make a single edge cross all the pieces that are colored at the same time."""
        groups = {}
        for piece in pieces:
            groups.setdefault(tuple(piece.intervals), []).append(piece)
        for group in groups.values():
            path = (min(piece.left for piece in group), max(piece.right for piece in group))
            for piece in group:
                piece.path = path

    def break_lines(words, space, max_width):
        lines, line_width = [[]], 0
        for word in words:
            if lines[-1] and line_width + space + word[2] > max_width:
                lines.append([])
                line_width = 0
            line_width += word[2] + (space if lines[-1] else 0)
            lines[-1].append(word)
        return lines

    def place_line(line, space, baseline, verse, timeline):
        width = sum(word[2] for word in line) + space * (len(line) - 1)
        right = (VIDEO_WIDTH + width) / 2
        contours = {}  # verse position -> contours
        for word_start, buffer, word_width in line:
            x, y = right - word_width, baseline
            for info, offset in zip(buffer.glyph_infos, buffer.glyph_positions):
                contours.setdefault(word_start + info.cluster, []).extend(
                    glyph_contours(
                        info.codepoint,
                        x + offset.x_offset * font_scale,
                        y - offset.y_offset * font_scale,
                    )
                )
                x += offset.x_advance * font_scale
                y -= offset.y_advance * font_scale
            right -= word_width + space
        return [
            piece
            for position, shape in sorted(contours.items())
            if shape
            for piece in make_pieces(verse[position], shape, timeline[position].times)
        ]

    return (layout_verse,)


@app.cell
def _(DAMMATAN, Piece, SHORT_VOWELS, SPLIT_TANWIN, TANWIN, cairo, merge_times):
    measuring_context = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))

    def bounds(contours):
        measuring_context.new_path()
        add_path(measuring_context, contours)
        return measuring_context.path_extents()  # left, top, right, bottom

    def add_path(context, contours):
        for contour in contours:
            for name, values in contour:
                getattr(context, name)(*values)

    def make_pieces(char, contours, times):
        left, _, right, _ = bounds(contours)
        if char not in TANWIN or not SPLIT_TANWIN:
            return [Piece(contours, left, right, merge_times(times))]

        vowel_times = merge_times(time for time in times if time[2] in SHORT_VOWELS)
        non_times = merge_times(time for time in times if time[2] not in SHORT_VOWELS)

        if char != DAMMATAN and len(contours) == 2:
            # two separate strokes, the upper one first
            first, second = sorted(contours, key=lambda contour: bounds([contour])[1])
            return [
                Piece([stroke], bounds([stroke])[0], bounds([stroke])[2], intervals)
                for stroke, intervals in ((first, vowel_times), (second, non_times))
            ]
        # a single shape: cut in the middle, the right half first
        middle = (left + right) / 2
        return [
            Piece(contours, middle, right, vowel_times),
            Piece(contours, left, middle, non_times),
        ]

    return add_path, make_pieces


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Step 5: frames and video
    """)


@app.cell
def _(
    BACKGROUND_COLOR,
    RECITED_COLOR,
    SILENT_COLOR,
    UPCOMING_COLOR,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    add_path,
    cairo,
    io,
    progress,
):
    def fill_piece(context, piece, color, left=None):
        """Fill a piece, from its right side to `left` (by default, all of it)."""
        left = piece.left if left is None else left
        context.save()
        context.rectangle(left, 0, piece.right - left, VIDEO_HEIGHT)
        context.clip()
        add_path(context, piece.contours)
        context.set_source_rgb(*color)
        context.fill()
        context.restore()

    def colored_share(piece, time):
        """Share of the piece already colored at `time`, from 0 to 1."""
        share = progress(piece.intervals, time)
        if piece.path is None or share in (0, 1):
            return share
        left, right = piece.path
        edge = right - share * (right - left)
        return min(max((piece.right - edge) / (piece.right - piece.left), 0), 1)

    def new_frame():
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, VIDEO_WIDTH, VIDEO_HEIGHT)
        return surface, cairo.Context(surface)

    class FrameDrawer:
        """Draws the frames. What does not move is kept from one frame to the next."""

        def __init__(self, pages):
            self.pages = pages
            self.background, self.background_context = new_frame()
            self.frame, self.frame_context = new_frame()
            self.drawn_state = None
            self.still = None

        def draw(self, time):
            page_index = max(i for i, page in enumerate(self.pages) if page.start <= time or i == 0)
            pieces = self.pages[page_index].pieces
            shares = [colored_share(piece, time) for piece in pieces]
            state = (page_index, tuple(shares))
            if state == self.drawn_state:
                return self.frame

            still = (page_index, tuple(share if share in (0, 1) else None for share in shares))
            if still != self.still:
                self.draw_background(pieces, shares)
                self.still = still

            self.frame_context.set_source_surface(self.background)
            self.frame_context.paint()
            for piece, share in zip(pieces, shares):
                if 0 < share < 1:
                    fill_piece(self.frame_context, piece, UPCOMING_COLOR)
                    edge = piece.right - share * (piece.right - piece.left)
                    fill_piece(self.frame_context, piece, RECITED_COLOR, left=edge)
            self.frame.flush()
            self.drawn_state = state
            return self.frame

        def draw_background(self, pieces, shares):
            self.background_context.set_source_rgb(*BACKGROUND_COLOR)
            self.background_context.paint()
            for piece, share in zip(pieces, shares):
                if not piece.intervals:
                    fill_piece(self.background_context, piece, SILENT_COLOR)
                elif share in (0, 1):
                    color = RECITED_COLOR if share else UPCOMING_COLOR
                    fill_piece(self.background_context, piece, color)

    def frame_to_png(pages, time):
        surface = FrameDrawer(pages).draw(time)
        png = io.BytesIO()
        surface.write_to_png(png)
        return png.getvalue()

    return FrameDrawer, frame_to_png


@app.cell
def _(
    AUDIO_BITRATE,
    FPS,
    FrameDrawer,
    VIDEO_CRF,
    VIDEO_HEIGHT,
    VIDEO_PRESET,
    VIDEO_WIDTH,
    math,
    mo,
    subprocess,
):
    def audio_duration(path):
        command = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0"]
        output = subprocess.run([*command, str(path)], capture_output=True, text=True, check=True)
        return float(output.stdout)

    def render_video(pages, audio_path, output_path):
        output_path.parent.mkdir(exist_ok=True)
        unfinished = output_path.with_suffix(".unfinished.mp4")
        command = [
            *("ffmpeg", "-y", "-v", "error"),
            *("-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{VIDEO_WIDTH}x{VIDEO_HEIGHT}"),
            *("-r", str(FPS), "-i", "-", "-i", str(audio_path)),
            *("-map", "0:v", "-map", "1:a"),
            *("-c:v", "libx264", "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF)),
            *("-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", AUDIO_BITRATE),
            *("-movflags", "+faststart", str(unfinished)),
        ]
        drawer = FrameDrawer(pages)
        encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
        frame_count = math.ceil(audio_duration(audio_path) * FPS)
        for number in mo.status.progress_bar(range(frame_count), title="Generating the video"):
            encoder.stdin.write(drawer.draw(number / FPS).get_data())
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("ffmpeg failed, see its message in the terminal")
        unfinished.replace(output_path)

    return (render_video,)


if __name__ == "__main__":
    app.run()
