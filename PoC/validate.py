import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(column=0)
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Label CSV validation
    """)


@app.cell
def _(mo):
    DATA_DIR = mo.notebook_dir() / "data"

    tracks = {
        f"{csv_path.parent.parent.name}/{csv_path.parent.name}": csv_path.parent
        for csv_path in sorted(DATA_DIR.glob("*/*/*_phonemes.csv"))
        if csv_path.name == f"{csv_path.parent.name}_phonemes.csv"
    }

    # `marimo edit validate.py -- --track <reciter>/<track>` opens a track directly
    cli_track = mo.cli_args().get("track")

    track_dropdown = mo.ui.dropdown(
        options=tracks,
        value=cli_track if cli_track in tracks else None,
        label="Track to validate",
    )
    track_dropdown
    return (track_dropdown,)


@app.cell
def _(mo, track_dropdown):
    mo.stop(track_dropdown.value is None, mo.md("Choose a track to start."))

    track_dir = track_dropdown.value
    CSV_FILE = track_dir / f"{track_dir.name}_phonemes.csv"
    # Cells that use it run again when the file is created or changed
    verse_file = mo.watch.file(track_dir / f"{track_dir.name}_uthmani_transcript.txt")
    notes_file = mo.watch.file(track_dir / "notes.md")
    return CSV_FILE, notes_file, verse_file


@app.cell
def _(Path, mo, verse_file):
    def save_verse(text: str) -> None:
        with open(verse_file, "x", encoding="utf-8") as file:
            file.write(f"{text.strip()}\n")

    verse_form = mo.ui.text_area(
        label="Uthmani text of this track, exactly as recited (including repetitions)",
        rows=4,
        full_width=True,
    ).form(
        submit_button_label="Save the text",
        validate=lambda text: None if text and text.strip() else "Enter the text.",
        on_change=save_verse,
    )
    verse_form if not Path(verse_file).exists() else None


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Preprocessing
    """)


@app.cell
def _():
    import csv
    import html
    import os
    import re
    import shutil
    import subprocess
    import tempfile
    import unicodedata
    import warnings
    from pathlib import Path

    from rapidfuzz.distance import Levenshtein

    return (
        Levenshtein,
        Path,
        csv,
        html,
        os,
        re,
        shutil,
        subprocess,
        tempfile,
        unicodedata,
        warnings,
    )


@app.cell
def _(mo):
    DARK_MODE = mo.app_meta().theme == "dark"
    return (DARK_MODE,)


@app.cell
def _(Path, mo, verse_file):
    mo.stop(not Path(verse_file).exists())

    UTHMANI_TRANSCRIPT = Path(verse_file).read_text(encoding="utf-8").strip()
    return (UTHMANI_TRANSCRIPT,)


@app.cell
def _(DARK_MODE, UTHMANI_TRANSCRIPT, render_html_arabic):
    render_html_arabic(UTHMANI_TRANSCRIPT, font_size=24, dark_mode=DARK_MODE)


@app.cell
def _(UTHMANI_TRANSCRIPT, as_readable_string, uthmani_to_imlaei):
    print(as_readable_string(UTHMANI_TRANSCRIPT))
    imlaei_transcript = uthmani_to_imlaei(UTHMANI_TRANSCRIPT, keep_alif_wasla=True)
    print(as_readable_string(imlaei_transcript))
    return (imlaei_transcript,)


@app.cell
def _(
    as_readable_string,
    imlaei_to_phonetic_transcript,
    imlaei_transcript,
    normalize_arabic,
):
    true_phonetic_transcript = imlaei_to_phonetic_transcript(imlaei_transcript)
    true_phonetic_transcript = normalize_arabic(true_phonetic_transcript)
    print(as_readable_string(true_phonetic_transcript))
    return (true_phonetic_transcript,)


@app.cell
def _(
    CSV_FILE,
    as_readable_string,
    mo,
    normalize_arabic,
    phonemes_to_phonetic_transcript,
    warnings,
):
    # The messages are kept for the PDF report, then shown here as usual
    with (
        warnings.catch_warnings(record=True) as _caught_warnings,
        mo.capture_stdout() as _printed,
    ):
        warnings.simplefilter("always")
        reconstructed_transcript = phonemes_to_phonetic_transcript(CSV_FILE)

    reconstruction_warnings = [str(caught.message) for caught in _caught_warnings]
    missed_sounds_text = _printed.getvalue()
    for _message in reconstruction_warnings:
        warnings.warn(_message)
    print(missed_sounds_text, end="")

    reconstructed_transcript = normalize_arabic(reconstructed_transcript)
    print(as_readable_string(reconstructed_transcript))
    return missed_sounds_text, reconstructed_transcript, reconstruction_warnings


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Tests
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test 1: Labels in the CSV are valid

    The following code checks every row of the CSV file for unknown letters, harakat, madd letters and neighboring sounds. Each warning gives the line number of the CSV row that contains the unknown value. If no warning is shown, all the labels are valid.

    If a warning appears, fix the corresponding row in the CSV file.
    """)


@app.cell
def _(CSV_FILE, HARAKAT_CSV, LETTERS, MADD_LETTERS, csv, warnings):
    invalid_labels = []

    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for line_num, row in enumerate(reader, start=2):
            prev_heared_letter_or_harakah = row["prev_heared_letter_or_harakah"].strip()
            letter = row["letter"].strip()
            harakah = row["harakah"].strip()
            madd = row["madd"].strip()
            next_heared_letter_or_harakah = row["next_heared_letter_or_harakah"].strip()

            if letter and letter not in LETTERS:
                invalid_labels.append(f"Row {line_num}: Unknown letter: {letter}")
            if harakah and harakah not in HARAKAT_CSV:
                invalid_labels.append(f"Row {line_num}: Unknown harakah: {harakah}")
            if madd and madd not in MADD_LETTERS:
                invalid_labels.append(f"Row {line_num}: Unknown madd: {madd}")
            if (
                prev_heared_letter_or_harakah
                and prev_heared_letter_or_harakah not in LETTERS
                and prev_heared_letter_or_harakah not in HARAKAT_CSV
            ):
                invalid_labels.append(
                    f"Row {line_num}: Unknown prev_heared_letter_or_harakah: {prev_heared_letter_or_harakah}"
                )
            if (
                next_heared_letter_or_harakah
                and next_heared_letter_or_harakah not in LETTERS
                and next_heared_letter_or_harakah not in HARAKAT_CSV
            ):
                invalid_labels.append(
                    f"Row {line_num}: Unknown next_heared_letter_or_harakah: {next_heared_letter_or_harakah}"
                )

    for invalid_label in invalid_labels:
        warnings.warn(invalid_label)
    return (invalid_labels,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test 2: Missing harakat
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The following line of code highlights the letters without harakat. Verify that all of them are expected to not have harakat (exp. madd letters).

    If any other letter is missing its harakah, go back and add the harakah in the CSV file.
    """)


@app.cell
def _(DARK_MODE, reconstructed_transcript, render_letters_without_harakat):
    render_letters_without_harakat(reconstructed_transcript, font_size=24, dark_mode=DARK_MODE)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    For the sake of comparison, this is the letters without harakat in the actual verse.
    """)


@app.cell
def _(DARK_MODE, imlaei_transcript, render_letters_without_harakat):
    render_letters_without_harakat(imlaei_transcript, font_size=24, dark_mode=DARK_MODE)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Test 3: Character by character comparison
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The following code compares the reconstructed phonetic transcript (from the CSV) with a phonetic transcript generated from the verse itself, taking into consideration the Arabic pronunciation and tajweed rules.

    It will highlight any differences between the two transcripts, which can help identify errors in the reconstruction process.
    """)


@app.cell
def _(
    DARK_MODE,
    compare_transcripts,
    reconstructed_transcript,
    true_phonetic_transcript,
):
    # You can set the `style` argument to "simple" to display the diff in a more compact way
    # or "ide" to display the diff in a more IDE-like way

    compare_transcripts(
        reconstructed_transcript, true_phonetic_transcript, style="ide", font_size=24, dark_mode=DARK_MODE
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This is a list of all the differences in a textual format.
    """)


@app.cell
def _(print_readable_diff, reconstructed_transcript, true_phonetic_transcript):
    print_readable_diff(
        reconstructed_transcript,
        true_phonetic_transcript
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Notes
    """)


@app.cell
def _(Path, mo, notes_file):
    notes = Path(notes_file).read_text(encoding="utf-8").strip() if Path(notes_file).exists() else ""

    mo.md(notes) if notes else mo.callout(
        f"No notes yet. Write them in {Path(notes_file)}", kind="warn"
    )
    return (notes,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## PDF report
    """)


@app.cell
def _(CSV_FILE, Path, mo, verse_file):
    mo.stop(not Path(verse_file).exists())

    report_file = CSV_FILE.with_name("validation_report.pdf")
    report_button = mo.ui.run_button(label="Generate the PDF report")
    overwrite_button = mo.ui.run_button(label="Overwrite it", kind="danger")
    report_button
    return overwrite_button, report_button, report_file


@app.cell
def _(
    UTHMANI_TRANSCRIPT,
    build_report_html,
    imlaei_transcript,
    invalid_labels,
    missed_sounds_text,
    mo,
    notes,
    overwrite_button,
    reconstructed_transcript,
    reconstruction_warnings,
    report_button,
    report_file,
    save_html_as_pdf,
    true_phonetic_transcript,
):
    mo.stop(not report_button.value and not overwrite_button.value)
    mo.stop(
        report_file.exists() and not overwrite_button.value,
        mo.callout(
            mo.vstack([mo.md(f"`{report_file.name}` already exists for this track."), overwrite_button]),
            kind="warn",
        ),
    )

    try:
        save_html_as_pdf(
            build_report_html(
                track_name=f"{report_file.parent.parent.name}/{report_file.parent.name}",
                uthmani_transcript=UTHMANI_TRANSCRIPT,
                imlaei_transcript=imlaei_transcript,
                true_phonetic_transcript=true_phonetic_transcript,
                reconstructed_transcript=reconstructed_transcript,
                invalid_labels=invalid_labels,
                reconstruction_messages=reconstruction_warnings + missed_sounds_text.splitlines(),
                notes=notes,
            ),
            report_file,
        )
    except (OSError, RuntimeError) as error:
        mo.stop(True, mo.callout(f"The report was not saved: {error}", kind="danger"))

    mo.callout(
        f"Saved to {report_file}" + ("" if notes else ". No notes yet, so it has no Notes section."),
        kind="success" if notes else "warn",
    )


@app.cell(column=1, hide_code=True)
def _(mo):
    mo.md(r"""
    # Constants
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Unicode characters
    """)


@app.cell
def _():
    FATHAH = "\u064e"  # َ  (U+064E)
    DAMMAH = "\u064f"  # ُ  (U+064F)
    KASRAH = "\u0650"  # ِ  (U+0650)
    SOKON = "\u0652"  # ْ  (U+0652)
    SHADDAH = "\u0651"  # ّ  (U+0651)

    FATHATAN = "\u064b"  # ً  (U+064B) - Tanwin Fath
    DAMMATAN = "\u064c"  # ٌ  (U+064C) - Tanwin Damm
    KASRATAN = "\u064d"  # ٍ  (U+064D) - Tanwin Kasr

    SHADDAH_FATHAH = f"{FATHAH}{SHADDAH}"  # َّ
    SHADDAH_DAMMAH = f"{DAMMAH}{SHADDAH}"  # ُّ
    SHADDAH_KASRAH = f"{KASRAH}{SHADDAH}"  # ِّ
    SHADDAH_FATHATAN = f"{FATHATAN}{SHADDAH}"  # ًّ
    SHADDAH_DAMMATAN = f"{DAMMATAN}{SHADDAH}"  # ٌّ
    SHADDAH_KASRATAN = f"{KASRATAN}{SHADDAH}"  # ٍّ
    return (
        DAMMAH,
        DAMMATAN,
        FATHAH,
        FATHATAN,
        KASRAH,
        KASRATAN,
        SHADDAH,
        SHADDAH_DAMMAH,
        SHADDAH_FATHAH,
        SHADDAH_KASRAH,
        SOKON,
    )


@app.cell
def _():
    STANDALONE_HAMZAH = "\u0621"
    HAMZAH_ON_ALIF = "\u0623"
    HAMZAH_ON_WAW = "\u0624"
    HAMZAH_BELOW_ALIF = "\u0625"
    HAMZAH_ON_YAA = "\u0626"
    return (
        HAMZAH_BELOW_ALIF,
        HAMZAH_ON_ALIF,
        HAMZAH_ON_WAW,
        HAMZAH_ON_YAA,
        STANDALONE_HAMZAH,
    )


@app.cell
def _():
    TATWEEL = "\u0640"  # ـ
    HAMZA_ABOVE_LINE = "\u0654"  # ٔ
    HAMZA_BELOW_LINE = "\u0655"  # ٕ
    DAGGER_ALIF = "\u0670"  # ٰ
    ALIF_WASLA = "\u0671"  # ٱ
    FARSI_YEH = "\u06cc"  # ی
    ARABIC_KEHEH = "\u06a9"  # ک
    QURANIC_SUKUN = "\u06e1"  # ۡ
    IQLAB_MIM = "\u06e2"  # ۢ
    QURANIC_ANNOTATIONS_RANGE = "\u0610-\u061a\u06d6-\u06e0\u06e2-\u06ed"
    HARAKAT_RANGE = "\u064b-\u065f\u0670"
    TANWIN_TO_SUKUN_RANGE = "\u064b-\u0652"
    return (
        ALIF_WASLA,
        ARABIC_KEHEH,
        DAGGER_ALIF,
        FARSI_YEH,
        HAMZA_ABOVE_LINE,
        HAMZA_BELOW_LINE,
        IQLAB_MIM,
        QURANIC_ANNOTATIONS_RANGE,
        QURANIC_SUKUN,
        TANWIN_TO_SUKUN_RANGE,
        TATWEEL,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Harakat
    """)


@app.cell
def _(
    DAMMAH,
    DAMMATAN,
    FATHAH,
    FATHATAN,
    KASRAH,
    KASRATAN,
    SHADDAH,
    SHADDAH_DAMMAH,
    SHADDAH_FATHAH,
    SHADDAH_KASRAH,
    SOKON,
):
    HARAKAT = {
        "fathah": FATHAH,
        "dammah": DAMMAH,
        "kasrah": KASRAH,
        "sokon": SOKON,
    }

    # label (in the CSV) of a silent shaddah sound (cf. Notes section for details)
    # this is used whenever one of these letters has a shaddah on it : ء ب ت د ض ط ك ق
    SILENCE_SHADDAH_CSV = "silence (shaddah)"

    HARAKAT_CSV = {
        "fathah": FATHAH,
        "dammah": DAMMAH,
        "kasrah": KASRAH,
        "sokon": SOKON,
        "sokon (shaddah)": SHADDAH,
        SILENCE_SHADDAH_CSV: SHADDAH,
    }

    SHADDAH_HARAKAT = {
        FATHAH: SHADDAH_FATHAH,
        DAMMAH: SHADDAH_DAMMAH,
        KASRAH: SHADDAH_KASRAH,
    }

    TANWIN_HARAKAT = {
        "fathatan": FATHATAN,
        "dammatan": DAMMATAN,
        "kasratan": KASRATAN,
    }

    ALL_HARAKAT = {
        FATHAH,
        DAMMAH,
        KASRAH,
        SOKON,
        FATHATAN,
        DAMMATAN,
        KASRATAN,
        SHADDAH,
    }
    return (
        ALL_HARAKAT,
        HARAKAT,
        HARAKAT_CSV,
        SHADDAH_HARAKAT,
        SILENCE_SHADDAH_CSV,
    )


@app.cell
def _():
    HARAKAT_REGEX = r"[\u064B-\u0650\u0652-\u065F\u0670]*"
    SHADDA_REGEX = r"\u0651"
    return HARAKAT_REGEX, SHADDA_REGEX


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Letters
    """)


@app.cell
def _(STANDALONE_HAMZAH):
    LETTERS = {
        "alif": "\u0627",
        "baa": "\u0628",
        "taa": "\u062a",
        "thaa": "\u062b",
        "jim": "\u062c",
        "7aa": "\u062d",
        "khaa": "\u062e",
        "dal": "\u062f",
        "thal": "\u0630",
        "raa": "\u0631",
        "zay": "\u0632",
        "sin": "\u0633",
        "shin": "\u0634",
        "sad": "\u0635",
        "dad": "\u0636",
        "Taa": "\u0637",
        "Daa": "\u0638",
        "3in": "\u0639",
        "ghin": "\u063a",
        "faa": "\u0641",
        "9af": "\u0642",
        "kaf": "\u0643",
        "lam": "\u0644",
        "mim": "\u0645",
        "non": "\u0646",
        "haa": "\u0647",
        "waw": "\u0648",
        "yaa": "\u064a",
        "hamzah": STANDALONE_HAMZAH,
    }

    MADD_LETTERS = {"alif", "waw", "yaa"}
    return LETTERS, MADD_LETTERS


@app.cell
def _(LETTERS, re):
    ALIF_MADDA = "\u0622"
    ALIF_MAQSURA = "\u0649"
    TAA_MARBUTA = "\u0629"

    ALIF_REGEX = re.escape(LETTERS["alif"])
    LAM_REGEX = re.escape(LETTERS["lam"])
    WAW_REGEX = re.escape(LETTERS["waw"])
    FAA_REGEX = re.escape(LETTERS["faa"])
    return (
        ALIF_MADDA,
        ALIF_MAQSURA,
        ALIF_REGEX,
        FAA_REGEX,
        LAM_REGEX,
        TAA_MARBUTA,
        WAW_REGEX,
    )


@app.cell
def _(
    ALIF_MAQSURA,
    HAMZAH_BELOW_ALIF,
    HAMZAH_ON_ALIF,
    HAMZAH_ON_WAW,
    HAMZAH_ON_YAA,
    STANDALONE_HAMZAH,
    TAA_MARBUTA,
):
    EXTENDED_LETTERS = {
        "hamzah": STANDALONE_HAMZAH,
        "alif_with_hamzah_above": HAMZAH_ON_ALIF,
        "waw_with_hamzah_above": HAMZAH_ON_WAW,
        "alif_with_hamzah_below": HAMZAH_BELOW_ALIF,
        "yaa_with_hamzah_above": HAMZAH_ON_YAA,
        "taa_marbuta": TAA_MARBUTA,
        "alif_maqsura": ALIF_MAQSURA,
    }
    return (EXTENDED_LETTERS,)


@app.cell
def _(
    ALIF_MADDA,
    ALIF_WASLA,
    HAMZAH_BELOW_ALIF,
    HAMZAH_ON_ALIF,
    HAMZAH_ON_YAA,
    LETTERS,
    re,
):
    SUN_LETTERS = {
        LETTERS["taa"],  # ت
        LETTERS["thaa"],  # ث
        LETTERS["dal"],  # د
        LETTERS["thal"],  # ذ
        LETTERS["raa"],  # ر
        LETTERS["zay"],  # ز
        LETTERS["sin"],  # س
        LETTERS["shin"],  # ش
        LETTERS["sad"],  # ص
        LETTERS["dad"],  # ض
        LETTERS["Taa"],  # ط
        LETTERS["Daa"],  # ظ
        LETTERS["lam"],  # ل
        LETTERS["non"],  # ن
    }

    MOON_LETTERS = {
        LETTERS["alif"],  # ا
        HAMZAH_ON_ALIF,  # أ
        HAMZAH_BELOW_ALIF,  # إ
        HAMZAH_ON_YAA,  # ئ
        ALIF_MADDA,  # آ (alif madda)
        ALIF_WASLA,  # ٱ
        LETTERS["baa"],  # ب
        LETTERS["jim"],  # ج
        LETTERS["7aa"],  # ح
        LETTERS["khaa"],  # خ
        LETTERS["3in"],  # ع
        LETTERS["ghin"],  # غ
        LETTERS["faa"],  # ف
        LETTERS["9af"],  # ق
        LETTERS["kaf"],  # ك
        LETTERS["mim"],  # م
        LETTERS["haa"],  # هـ
        LETTERS["waw"],  # و
        LETTERS["yaa"],  # ي
    }

    SUN_LETTERS_REGEX = "".join(re.escape(ch) for ch in SUN_LETTERS)
    MOON_LETTERS_REGEX = "".join(re.escape(ch) for ch in MOON_LETTERS)
    return MOON_LETTERS_REGEX, SUN_LETTERS_REGEX


@app.cell
def _(DAMMAH, FATHAH, KASRAH, LETTERS):
    NON_SAKINA_IDGHAM_LETTERS = {
        LETTERS["yaa"],  # ي
        LETTERS["raa"],  # ر
        LETTERS["mim"],  # م
        LETTERS["lam"],  # ل
        LETTERS["waw"],  # و
        LETTERS["non"],  # ن
    }

    NON_SAKINA_IKHFA_LETTERS = {
        LETTERS["sad"],   # ص
        LETTERS["thal"],  # ذ
        LETTERS["thaa"],  # ث
        LETTERS["kaf"],   # ك
        LETTERS["jim"],   # ج
        LETTERS["shin"],  # ش
        LETTERS["9af"],   # ق
        LETTERS["sin"],   # س
        LETTERS["dal"],   # د
        LETTERS["Taa"],   # ط
        LETTERS["zay"],   # ز
        LETTERS["faa"],   # ف
        LETTERS["taa"],   # ت
        LETTERS["dad"],   # ض
        LETTERS["Daa"],   # ظ
    }

    HARAKAH_OF_MADD_LETTER = {
        LETTERS["alif"]: FATHAH,
        LETTERS["waw"]: DAMMAH,
        LETTERS["yaa"]: KASRAH,
    }
    return (
        HARAKAH_OF_MADD_LETTER,
        NON_SAKINA_IDGHAM_LETTERS,
        NON_SAKINA_IKHFA_LETTERS,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Readable names
    """)


@app.cell
def _(
    ALIF_MADDA,
    ALIF_WASLA,
    DAGGER_ALIF,
    DAMMAH,
    DAMMATAN,
    FATHAH,
    FATHATAN,
    HAMZA_ABOVE_LINE,
    IQLAB_MIM,
    KASRAH,
    KASRATAN,
    QURANIC_SUKUN,
    SHADDAH,
    SOKON,
    TATWEEL,
):
    ARABIC_CHAR_NAMES = {
        FATHAH: "fathah",
        DAMMAH: "dammah",
        KASRAH: "kasrah",
        SOKON: "sokon",
        SHADDAH: "shaddah",
        FATHATAN: "fathatan",
        DAMMATAN: "dammatan",
        KASRATAN: "kasratan",
        TATWEEL: "tatweel",
        HAMZA_ABOVE_LINE: "hamza_above_line",
        DAGGER_ALIF: "dagger_alif",
        ALIF_WASLA: "alif_wasla",
        ALIF_MADDA: "alif_madda",
        # tajweed and quranic annotations
        IQLAB_MIM: "iqlab_mim",
        QURANIC_SUKUN: "quranic_sukun",
    }
    return (ARABIC_CHAR_NAMES,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Colors
    """)


@app.cell
def _():
    # colors - dark mode
    LIGHT_GREY = "#e0e0e0"
    MINT_GREEN = "#7ee787"
    TRANSLUCENT_GREEN = "rgba(46, 160, 67, 0.25)"
    CORAL_RED = "#ffa198"
    TRANSLUCENT_RED = "rgba(248, 81, 73, 0.25)"

    # colors - light mode
    DARK_GREY = "#1f2328"
    FOREST_GREEN = "#1a7f37"
    SOFT_GREEN_BG = "rgba(46, 160, 67, 0.18)"
    CRIMSON_RED = "#cf222e"
    SOFT_RED_BG = "rgba(255, 129, 130, 0.25)"

    # common colors
    BRIGHT_GREEN = "#88e788"
    BRIGHT_RED = "#d93025"

    # color palettes
    LIGHT_MODE_PALETTE = {
        "text": DARK_GREY,
        "green_text": FOREST_GREEN,
        "green_background": SOFT_GREEN_BG,
        "red_text": CRIMSON_RED,
        "red_background": SOFT_RED_BG,
        "bright_green": BRIGHT_GREEN,
        "bright_red": BRIGHT_RED,
    }

    DARK_MODE_PALETTE = {
        "text": LIGHT_GREY,
        "green_text": MINT_GREEN,
        "green_background": TRANSLUCENT_GREEN,
        "red_text": CORAL_RED,
        "red_background": TRANSLUCENT_RED,
        "bright_green": BRIGHT_GREEN,
        "bright_red": BRIGHT_RED,
    }
    return DARK_MODE_PALETTE, LIGHT_MODE_PALETTE


@app.cell(column=2, hide_code=True)
def _(mo):
    mo.md(r"""
    # Utils
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Normalization and readability
    """)


@app.cell
def _(unicodedata):
    def normalize_arabic(text):
        return unicodedata.normalize("NFC", text)

    return (normalize_arabic,)


@app.function
def is_printable_ascii(char: str) -> bool:
    return len(char) == 1 and 32 <= ord(char) <= 126


@app.cell
def _(ARABIC_CHAR_NAMES, EXTENDED_LETTERS, LETTERS):
    def char_to_readable_repr(char):
        if (
            char in LETTERS.values()
            or char in EXTENDED_LETTERS.values()
            or is_printable_ascii(char)
        ):
            return char
        if char in ARABIC_CHAR_NAMES:
            return f"[{ARABIC_CHAR_NAMES[char]}]"
        else:
            return f"\\u{ord(char):04x}"

    return (char_to_readable_repr,)


@app.cell
def _(char_to_readable_repr):
    def as_readable_string(text):
        return "".join(char_to_readable_repr(c) for c in text)

    return (as_readable_string,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Diffs
    """)


@app.cell
def _(Levenshtein):
    def print_diff(a, b):
        for tag, i1, i2, j1, j2 in Levenshtein.opcodes(a, b):
            if tag != "equal":
                print(f"{tag:7} a[{i1}:{i2}]={a[i1:i2]!r} -> b[{j1}:{j2}]={b[j1:j2]!r}")

    return


@app.cell
def _(Levenshtein, char_to_readable_repr):
    def print_readable_diff(a, b):
        for i, (tag, i1, i2, j1, j2) in enumerate(Levenshtein.opcodes(a, b)):
            if tag != "equal":
                astring = a[i1:i2]
                bstring = b[j1:j2]
                astring = "".join(char_to_readable_repr(c) for c in astring)
                bstring = "".join(char_to_readable_repr(c) for c in bstring)
                left = f"a[{i1}:{i2}]={astring!r}"
                right = f"b[{j1}:{j2}]={bstring!r}"
                print(f"{tag:<7} | {left:<25} -> {right}")

        if i == 0:
            print("No differences found.")

    return (print_readable_diff,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## HTML display
    """)


@app.cell
def _(DARK_MODE_PALETTE, LIGHT_MODE_PALETTE, html, mo):
    def render_html_arabic(
        text: str,
        color: str | None = None,
        font_size: int = 32,
        dark_mode: bool = False,
    ):
        palette = DARK_MODE_PALETTE if dark_mode else LIGHT_MODE_PALETTE
        color = color or palette["text"]

        return mo.Html(f"""
        <div dir="rtl" lang="ar" style="color: {color}; font-size: {font_size}px; font-family: 'Amiri', 'Noto Naskh Arabic', serif; line-height: 2;">
            {html.escape(text)}
        </div>
        """)

    return (render_html_arabic,)


@app.cell
def _(DARK_MODE_PALETTE, LIGHT_MODE_PALETTE, Levenshtein, html, mo):
    def render_colored_arabic_diff(a: str, b: str, font_size=32, dark_mode: bool = False):
        palette = DARK_MODE_PALETTE if dark_mode else LIGHT_MODE_PALETTE
        parts = []

        for tag, i1, i2, j1, j2 in Levenshtein.opcodes(a, b):
            if tag == "equal":
                parts.append(
                    f'<span style="color:{palette["text"]};">{html.escape(b[j1:j2])}</span>'
                )
            elif tag == "insert":
                parts.append(
                    f'<span style="color:{palette["bright_green"]}; font-weight:bold;">{html.escape(b[j1:j2])}</span>'
                )
            elif tag == "delete":
                parts.append(
                    f'<span style="color:{palette["bright_red"]}; font-weight:bold;">{html.escape(a[i1:i2])}</span>'
                )
            elif tag == "replace":
                parts.append(
                    f'<span style="color:{palette["bright_red"]}; font-weight:bold;">{html.escape(a[i1:i2])}</span>'
                )
                parts.append(
                    f'<span style="color:{palette["bright_green"]}; font-weight:bold;">{html.escape(b[j1:j2])}</span>'
                )

        return mo.Html(f"""
        <div dir="rtl" lang="ar" style="font-size: {font_size}px; font-family: 'Amiri', 'Noto Naskh Arabic', serif; line-height: 2;">
            {"".join(parts)}
        </div>
        """)

    return (render_colored_arabic_diff,)


@app.cell
def _(DARK_MODE_PALETTE, LIGHT_MODE_PALETTE, Levenshtein, html, mo):
    def render_ide_style_arabic_diff(a: str, b: str, font_size=32, dark_mode: bool = False):
        palette = DARK_MODE_PALETTE if dark_mode else LIGHT_MODE_PALETTE
        parts = []

        # Shared base style: padding gives breathing room for diacritics without breaking cursive flow
        base = "padding: 2px 3px; border-radius: 4px;"

        for tag, i1, i2, j1, j2 in Levenshtein.opcodes(a, b):
            if tag == "equal":
                parts.append(
                    f'<span style="color: {palette["text"]};">{html.escape(b[j1:j2])}</span>'
                )

            elif tag == "insert":
                # Soft green tint + high-contrast green text
                parts.append(
                    f'<span style="{base} background-color: {palette["green_background"]}; color: {palette["green_text"]};">'
                    f"{html.escape(b[j1:j2])}</span>"
                )

            elif tag == "delete":
                # Soft red tint + high-contrast red text (avoid line-through so diacritics stay legible)
                parts.append(
                    f'<span style="{base} background-color: {palette["red_background"]}; color: {palette["red_text"]}; opacity: 0.85;">'
                    f"{html.escape(a[i1:i2])}</span>"
                )

            elif tag == "replace":
                # Show replacement as old (red) -> new (green) for instant clarity
                parts.append(
                    f'<span style="{base} background-color: {palette["red_background"]}; color: {palette["red_text"]}; opacity: 0.85;">'
                    f"{html.escape(a[i1:i2])}</span>"
                )
                parts.append(
                    f'<span style="{base} background-color: {palette["green_background"]}; color: {palette["green_text"]}; margin-right: 2px;">'
                    f"{html.escape(b[j1:j2])}</span>"
                )

        return mo.Html(f"""
        <div dir="rtl" lang="ar" style="font-size: {font_size}px; font-family: 'Amiri', 'Noto Naskh Arabic', serif; line-height: 2.2;">
            {"".join(parts)}
        </div>
        """)

    return (render_ide_style_arabic_diff,)


@app.cell
def _(
    ALL_HARAKAT,
    DARK_MODE_PALETTE,
    EXTENDED_LETTERS,
    LETTERS,
    LIGHT_MODE_PALETTE,
    html,
    mo,
):
    def render_letters_without_harakat(
        text, font_size: int = 32, dark_mode: bool = False
    ):
        palette = DARK_MODE_PALETTE if dark_mode else LIGHT_MODE_PALETTE
        # display html of the text, but color in red all letters without harakat
        parts = []
        for i, char in enumerate(text):
            next_char = text[i + 1] if i + 1 < len(text) else None
            is_char_letter = char in LETTERS.values() or char in EXTENDED_LETTERS.values()
            is_next_char_harakah = next_char in ALL_HARAKAT
            color = palette["text"]  # default color for letters with harakat
            if is_char_letter and not is_next_char_harakah:
                color = palette["bright_red"]  # red for letters without harakat
            parts.append(f'<span style="color: {color};">{html.escape(char)}</span>')

        return mo.Html(f"""
        <div dir="rtl" lang="ar" style="font-size: {font_size}px; font-family: 'Amiri', 'Noto Naskh Arabic', serif; line-height: 2;">
                {"".join(parts)}
            </div>
            """)

    return (render_letters_without_harakat,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Comparison
    """)


@app.cell
def _(
    mo,
    render_colored_arabic_diff,
    render_html_arabic,
    render_ide_style_arabic_diff,
):
    def compare_transcripts(
        reconstructed_transcript, true_phonetic_transcript, style="simple", font_size=32, dark_mode=False
    ):
        """
        Compare two phonetic transcripts and render the differences in a visually appealing way.
        reconstructed_transcript: The phonetic transcript reconstructed from the CSV file.
        true_phonetic_transcript: The phonetic transcript generated from the verse.
        style: The style of rendering the differences. Options are "simple" or "ide".
        dark_mode: True if your IDE is on dark mode, False if light mode.
        """

        render_diff_function = (
            render_colored_arabic_diff
            if style == "simple"
            else render_ide_style_arabic_diff
        )

        return mo.vstack(
            [
                mo.md("#### Reconstructed phonetic transcript from CSV"),
                render_html_arabic(
                    reconstructed_transcript, font_size=font_size, dark_mode=dark_mode
                ),
                mo.md("#### Generated phonetic transcript from verse"),
                render_html_arabic(
                    true_phonetic_transcript, font_size=font_size, dark_mode=dark_mode
                ),
                mo.md(
                    "#### Changes to make to the CSV-reconstructed transcript to match the verse one"
                ),
                render_diff_function(
                    reconstructed_transcript, true_phonetic_transcript, font_size=font_size, dark_mode=dark_mode
                ),
                mo.md(
                    "#### Changes to make to the verse transcript to match the CSV-reconstructed one"
                ),
                render_diff_function(
                    true_phonetic_transcript, reconstructed_transcript, font_size=font_size, dark_mode=dark_mode
                ),
            ]
        )

    return (compare_transcripts,)


@app.cell(column=3, hide_code=True)
def _(mo):
    mo.md(r"""
    # Verse to phonetic transcript
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Quranic writing style conversion
    """)


@app.cell
def _(HARAKAT_REGEX, NON_SAKINA_IDGHAM_LETTERS, SHADDAH, SOKON, re):
    NO_HARAKAH_LOOKAHEAD = rf"(?![{HARAKAT_REGEX}{SOKON}{SHADDAH}])"
    IDGHAM_LETTERS_REGEX = "".join(re.escape(ch) for ch in NON_SAKINA_IDGHAM_LETTERS)


@app.cell
def _(
    ALIF_MAQSURA,
    ALIF_WASLA,
    ARABIC_KEHEH,
    DAGGER_ALIF,
    FARSI_YEH,
    HAMZAH_BELOW_ALIF,
    HAMZAH_ON_ALIF,
    HAMZAH_ON_WAW,
    HAMZAH_ON_YAA,
    HAMZA_ABOVE_LINE,
    HAMZA_BELOW_LINE,
    HARAKAT_REGEX,
    LETTERS,
    NON_SAKINA_IDGHAM_LETTERS,
    NON_SAKINA_IKHFA_LETTERS,
    QURANIC_ANNOTATIONS_RANGE,
    QURANIC_SUKUN,
    SHADDAH,
    SOKON,
    TANWIN_TO_SUKUN_RANGE,
    TATWEEL,
    re,
    unicodedata,
):
    def uthmani_to_imlaei(
        text: str, add_omitted_sukun: bool = True, keep_alif_wasla: bool = False
    ) -> str:
        # keep_alif_wasla=True keeps the alif wasla (ٱ) as is instead of turning it into ا.

        # 1. Strip Quranic stop signs and annotation marks
        text = re.sub(f"[{QURANIC_ANNOTATIONS_RANGE}]", "", text)

        # 2. Handle Waw/Yeh + Dagger Alif BEFORE turning Dagger Alif into regular Alif
        text = re.sub(
            f"{LETTERS['waw']}([{TANWIN_TO_SUKUN_RANGE}]*){DAGGER_ALIF}",
            # [TODO] check if the ([{TANWIN_TO_SUKUN_RANGE}]*) part is necessary
            f"{LETTERS['alif']}\\1",
            text,
        )  # الصَّلَوٰة -> الصَّلَاة
        text = text.replace(f"{ALIF_MAQSURA}{DAGGER_ALIF}", ALIF_MAQSURA)  # مُوسَىٰ -> مُوسَى

        # 3. Handle Uthmani standalone hamza sequences
        text = re.sub(
            rf"{TATWEEL}({HARAKAT_REGEX}?){HAMZA_ABOVE_LINE}", rf"{HAMZAH_ON_YAA}\1", text
        )  # ـٔ -> ئ
        text = text.replace(
            f"{LETTERS['alif']}{HAMZA_ABOVE_LINE}", HAMZAH_ON_ALIF
        )  # أ -> أ
        text = text.replace(
            f"{LETTERS['alif']}{HAMZA_BELOW_LINE}", HAMZAH_BELOW_ALIF
        )  # إ -> إ
        text = text.replace(f"{LETTERS['waw']}{HAMZA_ABOVE_LINE}", HAMZAH_ON_WAW)  # ؤ -> ؤ
        text = text.replace(f"{LETTERS['yaa']}{HAMZA_ABOVE_LINE}", HAMZAH_ON_YAA)  # ئ -> ئ

        # 4. Replace remaining Uthmani characters
        char_map = {
            QURANIC_SUKUN: SOKON,  # ۡ -> ْ
            FARSI_YEH: LETTERS["yaa"],  # ی -> ي
            ARABIC_KEHEH: LETTERS["kaf"],  # ک -> ك
            DAGGER_ALIF: LETTERS["alif"],  # ٰ -> ا
            TATWEEL: "",  # ـ -> removed
            HAMZA_ABOVE_LINE: "",  # ٔ -> removed
            HAMZA_BELOW_LINE: "",  # ٕ -> removed
        }
        if not keep_alif_wasla:
            char_map[ALIF_WASLA] = LETTERS["alif"]  # ٱ -> ا
        for uthmani_char, standard_char in char_map.items():
            text = text.replace(uthmani_char, standard_char)

        # 5. Normalize and clean whitespace
        text = unicodedata.normalize("NFC", text)
        text = re.sub(r"\s+", " ", text).strip()

        # 6. Add omitted sukun due to tajweed rules
        if add_omitted_sukun:
            mim, non, baa = LETTERS["mim"], LETTERS["non"], LETTERS["baa"]
            harakat = HARAKAT_REGEX.strip("[]")
            marks = harakat + SOKON + SHADDAH
            idgham = "".join(NON_SAKINA_IDGHAM_LETTERS)
            ikhfa = "".join(NON_SAKINA_IKHFA_LETTERS)

            # Mim + mim (idgham al-mutamathilayn): add sukun to 1st mim,
            # keep vowel on 2nd mim, drop shadda from 2nd mim
            text = re.sub(
                rf"{mim}(?![{marks}])(\s*)({mim})([{harakat}]?){SHADDAH}?",
                rf"{mim}{SOKON}\1\2\3",
                text,
            )
            # Nun sakinah iqlab: unmarked nun before baa -> add sukun to nun
            text = re.sub(
                rf"{non}(?![{marks}])(\s*{baa})",
                rf"{non}{SOKON}\1",
                text,
            )
            # Nun sakinah idgham: unmarked nun before idgham letter -> add sukun to nun
            text = re.sub(
                rf"{non}(?![{marks}])(\s*[{idgham}])",
                rf"{non}{SOKON}\1",
                text,
            )
            # Nun sakinah ikhfa: unmarked nun before ikhfa letter -> add sukun to nun
            text = re.sub(
                rf"{non}(?![{marks}])(\s*[{ikhfa}])",
                rf"{non}{SOKON}\1",
                text,
            )
            # Mim + baa (iqlab / ikhfa shafawi): unmarked mim before baa -> add sukun to mim
            text = re.sub(
                rf"{mim}(?![{marks}])(\s*{baa})",
                rf"{mim}{SOKON}\1",
                text,
            )

        return text

    return (uthmani_to_imlaei,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Spelled verse to phonetic transcription
    """)


@app.function
def remove_silent_alif(a):
    return a.replace("\u0671", "")


@app.cell
def _(
    ALIF_REGEX,
    FAA_REGEX,
    HARAKAT_REGEX,
    LAM_REGEX,
    MOON_LETTERS_REGEX,
    SHADDA_REGEX,
    SUN_LETTERS_REGEX,
    WAW_REGEX,
    re,
):
    CLITIC_REGEX = rf"(?:[{WAW_REGEX}{FAA_REGEX}]{HARAKAT_REGEX})?"

    SHAMSIYA_RE = re.compile(
        rf"(?P<prefix>(?:^|(?<=\s)))"
        rf"(?P<clitic>{CLITIC_REGEX})"
        rf"{ALIF_REGEX}{HARAKAT_REGEX}{LAM_REGEX}{HARAKAT_REGEX}"
        rf"(?P<sun>[{SUN_LETTERS_REGEX}])(?P<sun_marks>(?:{SHADDA_REGEX}?{HARAKAT_REGEX}))"
    )

    QAMARIYA_RE = re.compile(
        rf"(?P<prefix>(?:^|(?<=\s)))"
        rf"(?P<clitic>{CLITIC_REGEX})"
        rf"{ALIF_REGEX}{HARAKAT_REGEX}(?P<lam>{LAM_REGEX})(?P<lam_marks>{HARAKAT_REGEX})"
        rf"(?P<moon>[{MOON_LETTERS_REGEX}])(?P<moon_marks>{HARAKAT_REGEX})"
    )
    return QAMARIYA_RE, SHAMSIYA_RE


@app.cell
def _(
    ALIF_MADDA,
    ALIF_WASLA,
    DAMMAH,
    DAMMATAN,
    FATHAH,
    FATHATAN,
    HAMZAH_BELOW_ALIF,
    HAMZAH_ON_ALIF,
    HAMZAH_ON_WAW,
    HAMZAH_ON_YAA,
    KASRAH,
    KASRATAN,
    LAM_REGEX,
    LETTERS,
    NON_SAKINA_IDGHAM_LETTERS,
    QAMARIYA_RE,
    SHADDAH_FATHAH,
    SHAMSIYA_RE,
    SOKON,
    STANDALONE_HAMZAH,
    TAA_MARBUTA,
    re,
):
    def imlaei_to_phonetic_transcript(
        imlaei_text: str, include_non_sakina_rules: bool = True
    ) -> str:
        txt = imlaei_text

        # alif wasla (ٱ) is only present if `keep_alif_wasla` was set to True in `uthmani_to_imlaei`.
        # if the alif wasla is followed by lam, remove the wasla symbole.
        txt = re.sub(rf"{ALIF_WASLA}(?={LAM_REGEX})", LETTERS["alif"], txt)
        # remove all remaining alif wasla characters.
        txt = remove_silent_alif(txt)

        # explicit the dagger alif (madd) in Allah's name (الله) as a standalone alif
        txt = txt.replace(
            f"{LETTERS['alif']}{LETTERS['lam']}{LETTERS['lam']}{SHADDAH_FATHAH}{LETTERS['haa']}",
            f"{LETTERS['alif']}{LETTERS['lam']}{LETTERS['lam']}{SHADDAH_FATHAH}\
                {LETTERS['alif']}{LETTERS['haa']}",
        )

        # handle alif lam shamsia and alif lam qamaria
        # Shamsiya: drop alif + lam, keep prefix, clitic, sun letter + marks
        txt = SHAMSIYA_RE.sub(
            r"\g<prefix>\g<clitic>\g<sun>\g<sun_marks>",
            txt,
        )
        # Qamariya: drop alif, keep prefix, clitic, lam + marks, moon letter + marks
        txt = QAMARIYA_RE.sub(
            r"\g<prefix>\g<clitic>\g<lam>\g<lam_marks>\g<moon>\g<moon_marks>",
            txt,
        )

        # replace taa marbuta with regulat taa
        txt = txt.replace(f"{TAA_MARBUTA}", f"{LETTERS['taa']}")

        # normalize all hamzahs to standalone hamzahs
        txt = txt.replace(f"{HAMZAH_ON_ALIF}", f"{STANDALONE_HAMZAH}")
        txt = txt.replace(f"{HAMZAH_BELOW_ALIF}", f"{STANDALONE_HAMZAH}")
        txt = txt.replace(f"{HAMZAH_ON_WAW}", f"{STANDALONE_HAMZAH}")
        txt = txt.replace(f"{HAMZAH_ON_YAA}", f"{STANDALONE_HAMZAH}")

        # tanwin
        txt = txt.replace(
            f"{FATHATAN}{LETTERS['alif']}", f"{FATHAH}{LETTERS['non']}{SOKON}"
        )
        txt = txt.replace(f"{DAMMATAN}", f"{DAMMAH}{LETTERS['non']}{SOKON}")
        txt = txt.replace(f"{KASRATAN}", f"{KASRAH}{LETTERS['non']}{SOKON}")

        # alif madda
        # if alif madda comes at the beginning of the word, we replace it with hamzah + alif
        pattern = rf"(^|\s){re.escape(ALIF_MADDA)}"
        txt = re.sub(
            pattern,
            lambda m: f"{m.group(1)}{STANDALONE_HAMZAH}{LETTERS['alif']}",
            txt,
        )
        # otherwise, replace remaining ALIF_MADDA with a simple alif
        txt = txt.replace(ALIF_MADDA, LETTERS["alif"])

        txt = txt.replace(
            " ", ""
        )  # we remove spaces (so that non-sakina idgham rules can be
        # applied even if the words are separated by spaces)

        if include_non_sakina_rules:
            # apply non-sakina idgham rules
            for letter in NON_SAKINA_IDGHAM_LETTERS:
                txt = txt.replace(f"{LETTERS['non']}{SOKON}{letter}", f"{letter}")

            txt = txt.replace(
                f"{LETTERS['non']}{SOKON}{LETTERS['baa']}",
                f"{LETTERS['mim']}{SOKON}{LETTERS['baa']}",
            )

        return txt

    return (imlaei_to_phonetic_transcript,)


@app.cell(column=4, hide_code=True)
def _(mo):
    mo.md(r"""
    # Labeled phonemes CSV to phonetic transcript
    """)


@app.cell
def _(HARAKAH_OF_MADD_LETTER, HARAKAT, LETTERS, as_readable_string, warnings):
    def compatible_sounds(fst_letter_or_harakah, snd_letter_or_harakah) -> bool:
        # If both are harakahs, they must be the same type to be compatible
        if (
            fst_letter_or_harakah in HARAKAT.values()
            and snd_letter_or_harakah in HARAKAT.values()
        ):
            return fst_letter_or_harakah == snd_letter_or_harakah

        # If one is a harakah and the other is a letter, they are compatible
        # the letter must be the madd letter corresponding to the harakah
        # (alif for fathah, waw for dammah, yaa for kasrah)
        if (
            fst_letter_or_harakah in HARAKAT.values()
            and snd_letter_or_harakah in LETTERS.values()
        ):
            return (
                HARAKAH_OF_MADD_LETTER.get(snd_letter_or_harakah) == fst_letter_or_harakah
            )
        if (
            snd_letter_or_harakah in HARAKAT.values()
            and fst_letter_or_harakah in LETTERS.values()
        ):
            return (
                HARAKAH_OF_MADD_LETTER.get(fst_letter_or_harakah) == snd_letter_or_harakah
            )

        # If both are letters, they are compatible if they are the same letter
        if (
            fst_letter_or_harakah in LETTERS.values()
            and snd_letter_or_harakah in LETTERS.values()
        ):
            return fst_letter_or_harakah == snd_letter_or_harakah

        # Otherwise, raise a warning (a case wasn't handled)
        warnings.warn(
            "Unhandled case in compatible_sounds: "
            + f"{as_readable_string(fst_letter_or_harakah)} and {as_readable_string(snd_letter_or_harakah)}"
        )

        return False

    return (compatible_sounds,)


@app.cell
def _(
    HARAKAH_OF_MADD_LETTER,
    HARAKAT_CSV,
    LETTERS,
    SHADDAH,
    SHADDAH_HARAKAT,
    SILENCE_SHADDAH_CSV,
    SOKON,
    as_readable_string,
    compatible_sounds,
    csv,
    warnings,
):
    def phonemes_to_phonetic_transcript(path_to_csv):
        reconstructed_transcript = ""

        is_last_harakah_shaddah = False
        # a "silence (shaddah)" row is waiting for the shaddah to be written after the next harakah
        is_silence_shaddah_pending = False

        prev_mildly_heared_sounds = [None, None]
        mildly_heared_sounds = [None, None]
        prev_last_main_sound = None

        with open(path_to_csv, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_harakah = row["harakah"].strip()
                if raw_harakah == SILENCE_SHADDAH_CSV:
                    # total silence: it is not a sound, so it does not change the neighbouring sounds
                    is_silence_shaddah_pending = True
                    continue

                letter = row["letter"].strip()
                letter = LETTERS.get(letter) if letter else None
                madd_letter = row["madd"].strip()
                madd_letter = LETTERS.get(madd_letter) if madd_letter else None
                harakah = HARAKAT_CSV.get(raw_harakah) if raw_harakah else None

                prev_mildly_heared_sounds = mildly_heared_sounds
                mildly_heared_sounds = [
                    row["prev_heared_letter_or_harakah"].strip(),
                    row["next_heared_letter_or_harakah"].strip(),
                ]
                for i, sound in enumerate(mildly_heared_sounds):
                    if sound in LETTERS:
                        mildly_heared_sounds[i] = LETTERS[sound]
                    elif sound in HARAKAT_CSV:
                        mildly_heared_sounds[i] = HARAKAT_CSV[sound]
                    else:
                        mildly_heared_sounds[i] = None

                first_main_sound = letter if letter else harakah if harakah else madd_letter

                missed_sounds = []

                # check if the first heared main sound matches the previous end mildly heared sound
                if (
                    first_main_sound
                    and prev_mildly_heared_sounds[1]
                    and not compatible_sounds(
                        first_main_sound, prev_mildly_heared_sounds[1]
                    )
                ):
                    warnings.warn(
                        f"First main sound {as_readable_string(first_main_sound)} does not match"
                        + f" previous mildly heared sound {as_readable_string(prev_mildly_heared_sounds[1])}"
                    )
                    # if they don't match, this probably means that a phoneme was missed
                    missed_sounds.append(prev_mildly_heared_sounds[1])

                # check if the last heared main sound of previous line matches the current starting
                # mildly heared sound
                if (
                    prev_last_main_sound
                    and mildly_heared_sounds[0]
                    and not compatible_sounds(prev_last_main_sound, mildly_heared_sounds[0])
                ):
                    warnings.warn(
                        f"Last main sound of previous line {as_readable_string(prev_last_main_sound)} does not match"
                        + f" current starting mildly heared sound {as_readable_string(mildly_heared_sounds[0])}"
                    )
                    missed_sounds.append(mildly_heared_sounds[0])
                # update prev_last_main_sound
                prev_last_main_sound = (
                    madd_letter if madd_letter else harakah if harakah else letter
                )

                is_fst_main_sound_a_letter = first_main_sound in LETTERS.values()

                # add back in the missed letters or harakat
                if len(missed_sounds) == 1:
                    missed = missed_sounds[0]
                    # if `missed` is a letter, add a sukun on it
                    if missed in LETTERS.values() and is_fst_main_sound_a_letter:
                        missed += SOKON
                    reconstructed_transcript += missed
                    print(f"Missed sound {as_readable_string(missed)} added back in")

                elif len(missed_sounds) == 2:
                    missed1 = missed_sounds[0]
                    missed2 = missed_sounds[1]
                    if compatible_sounds(missed1, missed2):
                        # if the missed sound is a letter, and the first main sound is a letter
                        # the added letter need to have a sukun
                        if missed1 in LETTERS.values() and is_fst_main_sound_a_letter:
                            missed1 += SOKON
                        reconstructed_transcript += missed1
                        print(f"Missed sound {as_readable_string(missed1)} added back in")
                    else:
                        if missed1 in LETTERS.values() and is_fst_main_sound_a_letter:
                            missed1 += SOKON
                        reconstructed_transcript += missed1
                        print(f"Missed sound {as_readable_string(missed1)} added back in")

                        if missed2 in LETTERS.values() and is_fst_main_sound_a_letter:
                            missed2 += SOKON
                        reconstructed_transcript += missed2
                        print(f"Missed sound {as_readable_string(missed2)} added back in")

                if letter:
                    reconstructed_transcript += letter

                if harakah:
                    if harakah == SHADDAH:
                        is_last_harakah_shaddah = True
                    else:
                        if not is_last_harakah_shaddah:
                            reconstructed_transcript += harakah
                        else:
                            # If the previous harakah is a shaddah, add the appropriate shaddah harakah
                            shaddah_harakah = SHADDAH_HARAKAT.get(harakah)
                            reconstructed_transcript += shaddah_harakah
                        is_last_harakah_shaddah = False

                if madd_letter:
                    if is_last_harakah_shaddah:
                        reconstructed_transcript += SHADDAH
                    reconstructed_transcript += HARAKAH_OF_MADD_LETTER.get(madd_letter)
                    reconstructed_transcript += madd_letter
                    is_last_harakah_shaddah = False

                # the silence shaddah is written after the harakah of the letter it belongs to
                if is_silence_shaddah_pending and (harakah or madd_letter):
                    reconstructed_transcript += SHADDAH
                    is_silence_shaddah_pending = False

        if is_silence_shaddah_pending:
            warnings.warn("A 'silence (shaddah)' row was not followed by a harakah.")

        return reconstructed_transcript

    return (phonemes_to_phonetic_transcript,)


@app.cell(column=5, hide_code=True)
def _(mo):
    mo.md(r"""
    # PDF report
    """)


@app.cell
def _():
    REPORT_CSS = """
    @page { size: A4; margin: 18mm; }
    body { font-family: "Segoe UI", Arial, sans-serif; font-size: 11pt; line-height: 1.5; color: #1f2328; }
    h1, h2, h3, h4 { break-after: avoid; line-height: 1.25; }
    h2 { margin-top: 2em; border-bottom: 1px solid #d0d7de; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 9pt; background: #f6f8fa; padding: 8px; }
    .paragraph { display: block; margin: 0.5em 0; }
    .same-page { break-inside: avoid; }
    /* the phonetic transcripts have no spaces, so they would run off the page */
    [dir="rtl"] { overflow-wrap: anywhere; }
    """
    return (REPORT_CSS,)


@app.cell
def _(
    REPORT_CSS,
    as_readable_string,
    compare_transcripts,
    html,
    mo,
    print_readable_diff,
    render_html_arabic,
    render_letters_without_harakat,
):
    def build_report_html(
        track_name: str,
        uthmani_transcript: str,
        imlaei_transcript: str,
        true_phonetic_transcript: str,
        reconstructed_transcript: str,
        invalid_labels: list[str],
        reconstruction_messages: list[str],
        notes: str,
    ) -> str:
        def text_block(text: str) -> str:
            return f"<pre>{html.escape(text)}</pre>"

        with mo.capture_stdout() as text_diff:
            print_readable_diff(reconstructed_transcript, true_phonetic_transcript)

        parts = [
            f"<h1>Validation report: {html.escape(track_name)}</h1>",
            "<h2>Transcripts of the recitation</h2>",
            "<h3>Uthmani</h3>",
            render_html_arabic(uthmani_transcript, font_size=24).text,
            "<h3>Imlaei</h3>",
            render_html_arabic(imlaei_transcript, font_size=24).text,
            "<h2>Transcripts in readable characters</h2>",
            "<h3>Uthmani</h3>",
            text_block(as_readable_string(uthmani_transcript)),
            "<h3>Imlaei</h3>",
            text_block(as_readable_string(imlaei_transcript)),
            "<h3>Phonetic, generated from the verse</h3>",
            text_block(as_readable_string(true_phonetic_transcript)),
            "<h3>Phonetic, reconstructed from the CSV</h3>",
            text_block(as_readable_string(reconstructed_transcript)),
            "<h3>Warnings during the reconstruction</h3>",
            text_block("\n".join(reconstruction_messages) or "No warnings."),
            "<h2>Test 1: Labels in the CSV are valid</h2>",
            text_block("\n".join(invalid_labels) or "All the labels are valid."),
            "<h2>Test 2: Missing harakat</h2>",
            "<p>The letters without harakat are in red.</p>",
            "<h3>Transcript from the CSV</h3>",
            render_letters_without_harakat(reconstructed_transcript, font_size=24).text,
            "<h3>Actual verse</h3>",
            render_letters_without_harakat(imlaei_transcript, font_size=24).text,
            '<div class="same-page">',
            "<h2>Test 3: Character by character comparison</h2>",
            compare_transcripts(
                reconstructed_transcript, true_phonetic_transcript, style="ide", font_size=24
            ).text,
            "</div>",
            "<h4>List of the differences (a: from the CSV, b: from the verse)</h4>",
            text_block(text_diff.getvalue()),
        ]
        if notes:
            parts += ["<h2>Notes</h2>", mo.md(notes).text]

        return f"""<!doctype html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <title>Validation report: {html.escape(track_name)}</title>
            <style>{REPORT_CSS}</style>
        </head>
        <body>{"".join(parts)}</body>
        </html>"""

    return (build_report_html,)


@app.cell
def _(Path, os, shutil, subprocess, tempfile):
    def find_browser() -> str:
        for name in ("chrome", "google-chrome", "chromium", "msedge"):
            if path := shutil.which(name):
                return path

        for program in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
                path = Path(os.environ.get(variable, ""), program)
                if path.exists():
                    return str(path)

        raise RuntimeError("Chrome or Edge is needed to create the PDF, and neither was found.")

    def save_html_as_pdf(page: str, pdf_file: Path) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
            html_file = Path(temp_dir, "report.html")
            temp_pdf = Path(temp_dir, "report.pdf")
            html_file.write_text(page, encoding="utf-8")

            try:
                subprocess.run(
                    [
                        find_browser(),
                        "--headless",
                        "--disable-gpu",
                        "--no-pdf-header-footer",
                        # a separate profile, so that it also works while the browser is open
                        f"--user-data-dir={Path(temp_dir, 'profile')}",
                        f"--print-to-pdf={temp_pdf}",
                        html_file.as_uri(),
                    ],
                    capture_output=True,
                    timeout=60,
                )
            except subprocess.TimeoutExpired:
                raise RuntimeError("the browser took too long to create the PDF.") from None

            # the browser can fail without an error code
            if not temp_pdf.exists():
                raise RuntimeError("the browser did not create the PDF.")

            try:
                shutil.copyfile(temp_pdf, pdf_file)
            except PermissionError:
                raise RuntimeError(
                    f"{pdf_file.name} cannot be written. Close it if it is open in a PDF reader."
                ) from None

    return (save_html_as_pdf,)


if __name__ == "__main__":
    app.run()
