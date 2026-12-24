import marimo

__generated_with = "0.26.1"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # New track

    Creates `data/<reciter>/<project>/` with the source link and the audio, ready to be segmented.
    """)


@app.cell
def _():
    import re
    import shutil
    import tempfile
    from pathlib import Path

    import marimo as mo
    import yt_dlp

    return Path, mo, re, shutil, tempfile, yt_dlp


@app.cell
def _(mo):
    DATA_DIR = mo.notebook_dir() / "data"
    NAME_PATTERN = r"[A-Za-z0-9_-]+"
    # Requires a video ID, so that a playlist or channel link is refused
    YOUTUBE_PATTERN = (
        r"https://(www\.|m\.)?"
        r"(youtube\.com/(watch\?(.*&)?v=|shorts/)|youtu\.be/)[\w-]{11}([?&].*)?"
    )
    return DATA_DIR, NAME_PATTERN, YOUTUBE_PATTERN


@app.cell
def _(NAME_PATTERN, YOUTUBE_PATTERN, re):
    def validate_inputs(values: dict) -> str | None:
        for field in ("reciter", "project"):
            if not re.fullmatch(NAME_PATTERN, values[field].strip()):
                return f"The {field} name can only contain letters, digits, '-' and '_'."
        if not re.fullmatch(YOUTUBE_PATTERN, values["url"].strip()):
            return "Enter the full link of a YouTube video (https://...)."
        return None

    return (validate_inputs,)


@app.cell
def _():
    class PrintLogger:
        """Without a logger, yt-dlp writes to the raw console, which can fail in marimo."""

        def debug(self, message: str) -> None:
            print(message)

        warning = error = debug

    return (PrintLogger,)


@app.cell
def _(Path, PrintLogger, shutil, tempfile, yt_dlp):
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


@app.cell
def _(mo, validate_inputs):
    form = (
        mo.md("{reciter}\n\n{project}\n\n{url}")
        .batch(
            reciter=mo.ui.text(label="Reciter", placeholder="alhussary"),
            project=mo.ui.text(label="Project name", placeholder="alkawthar"),
            url=mo.ui.text(
                label="YouTube link",
                placeholder="https://www.youtube.com/watch?v=...",
                full_width=True,
            ),
        )
        .form(submit_button_label="Create project", validate=validate_inputs)
    )
    form
    return (form,)


@app.cell
def _(DATA_DIR, download_mp3, form, mo, yt_dlp):
    mo.stop(form.value is None)

    reciter, project, url = (
        form.value[field].strip() for field in ("reciter", "project", "url")
    )
    track_dir = DATA_DIR / reciter / project
    mp3_path = track_dir / f"{project}.mp3"
    link_path = track_dir / f"{project}_link.txt"

    mo.stop(
        mp3_path.exists(),
        mo.callout(f"{mp3_path} already exists. Nothing was changed.", kind="warn"),
    )
    # A fresh clone has the links but not the audio, so the same link is accepted
    mo.stop(
        link_path.exists() and link_path.read_text(encoding="utf-8").strip() != url,
        mo.callout(
            f"{link_path} already contains a different link. Nothing was changed.",
            kind="warn",
        ),
    )

    try:
        with mo.status.spinner(title="Downloading the audio..."):
            download_mp3(url, mp3_path)
    except yt_dlp.utils.DownloadError as error:
        mo.stop(True, mo.callout(f"Download failed: {error}", kind="danger"))

    if not link_path.exists():
        link_path.write_text(f"{url}\n", encoding="utf-8")
    return mp3_path, project, track_dir


@app.cell
def _(mo, mp3_path, project, track_dir):
    mo.vstack(
        [
            mo.callout(f"Project created in {track_dir}", kind="success"),
            mo.audio(mp3_path),
            mo.md(f"""
    ## Now segment the audio in Audacity

    1. Open `{mp3_path.name}` from the project folder.
    2. Select each phoneme and press `Ctrl+B` to label it with a short hint (`bi`, `s`, `m`...).
    3. Save the Audacity project as `{project}.aup3` in the project folder.
    4. Export the labels as `{project}_phonemes.txt` in the same folder.
    """),
        ]
    )


if __name__ == "__main__":
    app.run()
