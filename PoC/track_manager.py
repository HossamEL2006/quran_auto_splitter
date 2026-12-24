import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(column=0, hide_code=True)
def _(mo):
    mo.md(r"""
    # Tracks

    Creates or reopens `data/<reciter>/<project>/`, then goes through the steps: segmentation,
    labeling, and export to CSV. Nothing that already exists is overwritten.
    """)


@app.cell(column=0)
def _(
    NEW_TRACK,
    OPEN_TRACK,
    existing_track_buttons,
    get_mode,
    mo,
    new_track_form,
    open_track_form,
    select_mode,
):
    mode_dropdown = mo.ui.dropdown(
        options=[NEW_TRACK, OPEN_TRACK],
        value=get_mode(),
        allow_select_none=False,
        label="What do you want to do?",
        on_change=select_mode,
    )

    if get_mode() == NEW_TRACK:
        track_form = new_track_form()
        track_inputs = [track_form]
    else:
        track_form = open_track_form()
        track_buttons = existing_track_buttons()
        track_inputs = [
            track_form,
            mo.md("Or pick an existing track:"),
            mo.hstack(track_buttons, justify="start", wrap=True)
            if len(track_buttons)
            else mo.md("*No tracks yet.*"),
        ]

    mo.vstack([mode_dropdown, *track_inputs])


@app.cell(column=0)
def _(DATA_DIR, download_mp3, get_selected_track, is_track, mo, yt_dlp):
    mo.stop(get_selected_track() is None)

    reciter, project, typed_link = get_selected_track()
    track_dir = DATA_DIR / reciter / project
    mp3_path = track_dir / f"{project}.mp3"
    link_path = track_dir / f"{project}_link.txt"

    saved_link = (
        link_path.read_text(encoding="utf-8").strip() if link_path.exists() else None
    )
    project_exists = is_track(track_dir)

    # A fresh clone has the links but not the audio
    if not mp3_path.exists():
        try:
            with mo.status.spinner(title="Downloading the audio..."):
                download_mp3(saved_link or typed_link, mp3_path)
        except yt_dlp.utils.DownloadError as error:
            mo.stop(True, mo.callout(f"Download failed: {error}", kind="danger"))

    if not project_exists:
        link_path.write_text(f"{typed_link}\n", encoding="utf-8")

    messages = [
        mo.callout(
            f"Project {'opened' if project_exists else 'created'}: {track_dir}",
            kind="success",
        )
    ]
    if project_exists and typed_link and typed_link != saved_link:
        messages.append(
            mo.callout(
                "This project already exists, so the link you typed was ignored. "
                f"Its saved link: {saved_link}",
                kind="warn",
            )
        )
    mo.vstack([*messages, mo.audio(mp3_path)])
    return mp3_path, project, reciter, track_dir


@app.cell(column=0)
def _(Path, mo, mp3_path, project, txt_file):
    mo.md(f"""
    ## Step 1: segment the audio in Audacity

    1. Open `{mp3_path.name}` from the project folder.
    2. Select each phoneme and press `Ctrl+B` to label it with a short hint (`bi`, `s`, `m`...).
    3. Save the Audacity project as `{project}.aup3` in the project folder.
    4. Export the labels as `{Path(txt_file).name}` in the same folder.

    {"✅ Labels file found." if Path(txt_file).exists() else "⏳ Waiting for the labels file..."}
    """)


@app.cell(column=0)
def _(Path, mo, ods_file, txt_file):
    mo.stop(not Path(txt_file).exists() and not Path(ods_file).exists())

    sheet_button = mo.ui.run_button(
        label="Start step 2: generate the labeling sheet",
        disabled=Path(ods_file).exists(),
    )
    mo.vstack([mo.md("## Step 2: label the phonemes"), sheet_button])
    return (sheet_button,)


@app.cell(column=0)
def _(
    Path,
    TEMPLATE_PATH,
    generate_labeling_sheet,
    mo,
    mp3_path,
    ods_file,
    sheet_button,
    subprocess,
    txt_file,
):
    if sheet_button.value:
        try:
            with mo.status.spinner(title="Cutting the clips and creating the sheet..."):
                generate_labeling_sheet(
                    Path(txt_file), mp3_path, TEMPLATE_PATH, Path(ods_file)
                )
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            mo.stop(True, mo.callout(f"Step 2 failed: {error}", kind="danger"))

    mo.stop(not Path(ods_file).exists())
    mo.md(f"""
    ✅ Labeling sheet ready.

    1. Open `{Path(ods_file).name}` in LibreOffice, with macros enabled for the "Play" links.
    2. Fill in the labels of every phoneme.
    3. Save the sheet, then start step 3.
    """)


@app.cell(column=0)
def _(Path, csv_file, mo, ods_file):
    mo.stop(not Path(ods_file).exists())

    csv_button = mo.ui.run_button(
        label="Start step 3: export the labels to CSV",
        disabled=Path(csv_file).exists(),
    )
    mo.vstack([mo.md("## Step 3: export the labels"), csv_button])
    return (csv_button,)


@app.cell(column=0)
def _(Path, csv_button, csv_file, export_csv, mo, ods_file, project, reciter):
    if csv_button.value:
        try:
            export_csv(Path(ods_file), Path(csv_file))
        except (OSError, ValueError) as error:
            mo.stop(True, mo.callout(f"Step 3 failed: {error}", kind="danger"))

    mo.stop(not Path(csv_file).exists())
    mo.md(f"""
    ✅ Labels exported to `{Path(csv_file).name}`.

    **Next:** validate the labels. Run this from the `PoC` folder:

    ```powershell
    uv run marimo edit validate.py -- --track {reciter}/{project}
    ```
    """)


@app.cell(column=1)
def _():
    import re
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    import marimo as mo
    import yt_dlp

    from labeling_sheet import export_csv, generate_labeling_sheet

    return (
        Path,
        export_csv,
        generate_labeling_sheet,
        mo,
        re,
        shutil,
        subprocess,
        tempfile,
        yt_dlp,
    )


@app.cell(column=1)
def _(mo):
    DATA_DIR = mo.notebook_dir() / "data"
    NEW_TRACK = "New track"
    OPEN_TRACK = "Open track"
    TEMPLATE_PATH = mo.notebook_dir() / "templates" / "phoneme_labels_template.ods"
    NAME_PATTERN = r"[A-Za-z0-9_-]+"
    # Requires a video ID, so that a playlist or channel link is refused
    YOUTUBE_PATTERN = (
        r"https://(www\.|m\.)?"
        r"(youtube\.com/(watch\?(.*&)?v=|shorts/)|youtu\.be/)[\w-]{11}([?&].*)?"
    )
    return (
        DATA_DIR,
        NAME_PATTERN,
        NEW_TRACK,
        OPEN_TRACK,
        TEMPLATE_PATH,
        YOUTUBE_PATTERN,
    )


@app.class_definition(column=1)
class PrintLogger:
    """Without a logger, yt-dlp writes to the raw console, which can fail in marimo."""

    def debug(self, message: str) -> None:
        print(message)

    warning = error = debug


@app.cell(column=1)
def _(Path, shutil, tempfile, yt_dlp):
    def download_mp3(url: str, mp3_path: Path) -> None:
        # The temporary folder keeps partial files of a failed download out of the dataset
        with tempfile.TemporaryDirectory() as temp_dir:
            options = {
                "format": "bestaudio/best",
                "paths": {"home": temp_dir},
                "outtmpl": "audio.%(ext)s",
                "noplaylist": True,
                "noprogress": True,
                "logger": PrintLogger(),
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])
            mp3_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(Path(temp_dir) / "audio.mp3", mp3_path)

    return (download_mp3,)


@app.cell(column=1)
def _(DATA_DIR, Path):
    def is_track(track_dir: Path) -> bool:
        project = track_dir.name
        return any(
            (track_dir / name).exists() for name in (f"{project}.mp3", f"{project}_link.txt")
        )

    def find_tracks() -> list[tuple[str, str]]:
        return sorted(
            (path.parent.name, path.name) for path in DATA_DIR.glob("*/*") if is_track(path)
        )

    return find_tracks, is_track


@app.cell(column=1)
def _(DATA_DIR, NAME_PATTERN, YOUTUBE_PATTERN, is_track, re):
    def validate_names(values: dict) -> str | None:
        for field in ("reciter", "project"):
            if not re.fullmatch(NAME_PATTERN, values[field].strip()):
                return f"The {field} name can only contain letters, digits, '-' and '_'."
        return None

    def validate_new_track(values: dict) -> str | None:
        if error := validate_names(values):
            return error
        if not re.fullmatch(YOUTUBE_PATTERN, values["url"].strip()):
            return "Enter the full link of a YouTube video (https://...)."
        return None

    def validate_open_track(values: dict) -> str | None:
        if error := validate_names(values):
            return error
        reciter, project = values["reciter"].strip(), values["project"].strip()
        if not is_track(DATA_DIR / reciter / project):
            return f"There is no track {reciter}/{project}."
        return None

    return validate_new_track, validate_open_track


@app.cell(column=1)
def _(NEW_TRACK, mo):
    # A cell can't read the value of a dropdown it creates, so the choice is kept in a state.
    # Self loops let the dropdown rerun its own cell, to show the matching form.
    get_mode, set_mode = mo.state(NEW_TRACK, allow_self_loops=True)
    # (reciter, project, YouTube link or None), set by the forms and the track buttons
    get_selected_track, set_selected_track = mo.state(None)

    def select_mode(mode: str) -> None:
        set_selected_track(None)
        set_mode(mode)

    return get_mode, get_selected_track, select_mode, set_selected_track


@app.cell(column=1)
def _(
    find_tracks,
    mo,
    set_selected_track,
    validate_new_track,
    validate_open_track,
):
    def select_track(values: dict) -> None:
        link = values.get("url", "").strip() or None
        set_selected_track((values["reciter"].strip(), values["project"].strip(), link))

    def name_fields() -> dict:
        return {
            "reciter": mo.ui.text(label="Reciter", placeholder="alhussary"),
            "project": mo.ui.text(label="Track name", placeholder="alkawthar"),
        }

    def new_track_form():
        url = mo.ui.text(
            label="YouTube link",
            placeholder="https://www.youtube.com/watch?v=...",
            full_width=True,
        )
        return (
            mo.md("{reciter}\n\n{project}\n\n{url}")
            .batch(**name_fields(), url=url)
            .form(
                submit_button_label="Create track",
                validate=validate_new_track,
                on_change=select_track,
            )
        )

    def open_track_form():
        return (
            mo.md("{reciter}\n\n{project}")
            .batch(**name_fields())
            .form(
                submit_button_label="Open track",
                validate=validate_open_track,
                on_change=select_track,
            )
        )

    def existing_track_buttons():
        return mo.ui.array(
            [
                mo.ui.button(
                    label=f"{reciter} / {project}",
                    on_change=lambda _, track=(reciter, project, None): set_selected_track(
                        track
                    ),
                )
                for reciter, project in find_tracks()
            ]
        )

    return existing_track_buttons, new_track_form, open_track_form


@app.cell(column=1)
def _(mo, project, track_dir):
    # Cells that use these run again when the file is created, changed or deleted
    txt_file = mo.watch.file(track_dir / f"{project}_phonemes.txt")
    ods_file = mo.watch.file(track_dir / f"{project}_phonemes.ods")
    csv_file = mo.watch.file(track_dir / f"{project}_phonemes.csv")
    return csv_file, ods_file, txt_file


if __name__ == "__main__":
    app.run()
