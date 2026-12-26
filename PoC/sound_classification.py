import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Sound classification using MFCCs

    ## Main
    """)


@app.cell(column=0)
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from collections.abc import Callable
    from pathlib import Path

    import librosa
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    return Callable, Path, librosa, np, pd, plt


@app.cell
def _():
    TRACKS = ["alhussary/alkawthar", "alhussary/annahl78"]

    CATEGORIES = {
        "Vowel": ["fathah", "dammah", "kasrah", "alif", "waw", "yaa"],
        "Liquid": ["lam", "raa", "waw", "yaa", "3in"],
        "Nasal": ["mim", "non"],
        "Fricative": [
            "thaa", "7aa", "khaa", "thal", "zay", "sin", "shin", "sad", "Daa", "ghin", "faa", "haa",
        ],
        "Stop": ["hamzah", "baa", "taa", "jim", "dal", "dad", "Taa", "9af", "kaf"],
        "Silence": ["silence (shaddah)"],
    }
    MIN_GAP = 0.1  # seconds

    SAMPLE_RATE = 22050
    # Arguments of librosa.feature.melspectrogram: 23 ms frames, every 10 ms
    MEL_SETTINGS = {"n_fft": 512, "hop_length": 220, "n_mels": 40, "fmin": 0, "fmax": 8000}
    # Energy below this is treated as silence (-60 dB)
    SILENCE_POWER = 1e-6

    TRACK_COLORS = {"alhussary/alkawthar": "#257de0", "alhussary/annahl78": "#f47230"}
    return CATEGORIES, MEL_SETTINGS, MIN_GAP, SAMPLE_RATE, TRACKS


@app.cell
def _(TRACKS, load_tracks):
    segments, audios = load_tracks(TRACKS)
    return audios, segments


@app.cell
def _(segments):
    segments.columns


@app.cell
def _(audios, plt):
    fig, ax = plt.subplots(figsize=(10, 2))
    ax.plot(audios["alhussary/alkawthar"])
    fig


@app.cell
def _(CATEGORIES, find_gaps, get_category, pd, segments):
    _categories = pd.Series( # build a column of categories
        [get_category(row.letter, row.harakah, row.madd) for row in segments.itertuples()], index=segments.index
    )
    segments_by_category = {category: segments[_categories == category] for category in CATEGORIES}
    segments_by_category["Silence"] = pd.concat([segments_by_category["Silence"], find_gaps(segments)], ignore_index=True)
    type(segments_by_category), type(next(iter(segments_by_category))), type(next(iter(segments_by_category.values())))
    return (segments_by_category,)


@app.cell
def _(audios, get_frames, segments, segments_by_category):
    frames = get_frames(audios, segments, segments_by_category)
    frames.columns
    return (frames,)


@app.cell
def _(CATEGORIES, TRACKS, merge_segments, mo):
    mo.vstack(
        [
            item
            for category in CATEGORIES
            for item in (
                mo.md(f"All {category.lower()} segments:"),
                merge_segments(category, TRACKS, scramble=True),
            )
        ]
    )

    return


@app.cell
def _(CATEGORIES, TRACKS, merge_frames, mo):
    mo.vstack(
        [
            item
            for category in CATEGORIES
            for item in (
                mo.md(f"All {category.lower()} frames:"),
                merge_frames(category, TRACKS, scramble=True),
            )
        ]
    )


@app.cell(column=1, hide_code=True)
def _(mo):
    mo.md(r"""
    ## Utils
    """)


@app.cell
def _(SAMPLE_RATE, librosa, mo, np, pd):
    def load_track(track: str) -> tuple[pd.DataFrame, np.ndarray]:
        """Returns the labels (one row per segment) and the audio samples of a track."""
        track_dir = mo.notebook_dir() / "data" / track
        labels = pd.read_csv(track_dir / f"{track_dir.name}_phonemes.csv", encoding="utf-8")
        audio, _ = librosa.load(track_dir / f"{track_dir.name}.mp3", sr=SAMPLE_RATE)
        return labels, audio

    return (load_track,)


@app.cell
def _(load_track, np, pd):
    def load_tracks(tracks: list[str]) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
        """Returns the labels of all the tracks in one table, and the audio samples of each track."""
        tables = []
        audios = {}
        for track in tracks:
            labels, audios[track] = load_track(track)
            labels.insert(0, "track", track)
            tables.append(labels)
        return pd.concat(tables, ignore_index=True), audios

    return (load_tracks,)


@app.cell
def _(MIN_GAP, pd):
    def find_gaps(segments: pd.DataFrame) -> pd.DataFrame:
        """Returns the unlabeled gaps of at least MIN_GAP seconds between the segments of each track."""
        next_start = segments.groupby("track")["start_time"].shift(-1)
        gaps = pd.DataFrame({"track": segments["track"], "start_time": segments["end_time"], "end_time": next_start})
        return gaps[gaps["end_time"] - gaps["start_time"] >= MIN_GAP]

    return (find_gaps,)


@app.cell
def _(CATEGORIES, pd):
    def get_category(row_letter, row_harakah, row_madd) -> str | None:
        """Category of a labeled row, or None if it contains both a consonant and a vowel."""

        # if the row contains a madd-letter or a non-sokon harakah
        has_vowel = row_harakah in CATEGORIES["Vowel"] or pd.notna(row_madd)

        if pd.isna(row_letter): # if the row doesn't have a consonant
            # and it has a non-sokon vowel, then the category is "Vowel"
            # Otherwise it must be a "silence (shaddah)"
            # Because other values that the "harakah" field takes must be paired with a consonant
            return "Vowel" if has_vowel else "Silence"
        if has_vowel: # If the row had a letter and a consonant
            return None # Return None (could be improved by splitting the audio into 2 parts)
        return next(
            # loop through (category, its_sounds), and return the first matching category
            # check if category != "Vowel" to avoid returning it when letter in ("waw", "yaa")
            category for category, sounds in CATEGORIES.items() if category != "Vowel" and row_letter in sounds
        )

    return (get_category,)


@app.cell
def _(MEL_SETTINGS, SAMPLE_RATE, np, pd):
    def get_frames(
        audios: dict[str, np.ndarray], segments: pd.DataFrame, segments_by_category: dict[str, pd.DataFrame]
    ) -> pd.DataFrame:
        """Returns one row per frame of every track.

        It contains its center, start and end (s), and the category and labels of its segment, if it has one.
        """
        details = ["letter", "harakah", "madd", "prev_heared_letter_or_harakah", "next_heared_letter_or_harakah"]
        half_frame = MEL_SETTINGS["n_fft"] / 2 / SAMPLE_RATE
        tables = []
        for track, audio in audios.items():
            frame_count = 1 + len(audio) // MEL_SETTINGS["hop_length"]  # same number of frames as librosa
            times = np.arange(frame_count) * MEL_SETTINGS["hop_length"] / SAMPLE_RATE
            duration = len(audio) / SAMPLE_RATE
            tables.append(
                pd.DataFrame(
                    {
                        "track": track,
                        "time": times,
                        "start_time": (times - half_frame).clip(0, duration),
                        "end_time": (times + half_frame).clip(0, duration),
                        "category": None,
                        **dict.fromkeys(details),
                    }
                )
            )
        frames = pd.concat(tables, ignore_index=True)

        def is_inside(row) -> pd.Series:
            return (
                (frames["track"] == row.track)
                & (frames["time"] >= row.start_time)
                & (frames["time"] < row.end_time)
            )

        for row in segments.itertuples():
            frames.loc[is_inside(row), details] = [getattr(row, column) for column in details]
        for category, rows in segments_by_category.items():
            for row in rows.itertuples():
                frames.loc[is_inside(row), "category"] = category
        return frames

    return (get_frames,)


@app.cell(column=2, hide_code=True)
def _(mo):
    mo.md(r"""
    ## UI and Debugging
    """)


@app.cell
def _(Path, mo):
    def play_audio(path: str | Path) -> mo.Html:
        """Audio player for an mp3 file."""
        return mo.audio(Path(path))

    return


@app.cell
def _(SAMPLE_RATE, audios, mo, np):
    def play_segment(track: str, start: float, end: float) -> mo.Html:
        """Audio player for the part of a track between two times, in seconds."""
        samples = audios[track][int(start * SAMPLE_RATE) : int(end * SAMPLE_RATE)]
        # Without normalize=False, quiet parts would be played as loud as the others.
        # It only accepts samples between -1 and 1, and a few peaks of annahl78 are slightly above.
        return mo.audio(np.clip(samples, -1, 1), rate=SAMPLE_RATE, normalize=False)

    return


@app.cell
def _(
    Callable,
    MEL_SETTINGS,
    SAMPLE_RATE,
    audios,
    frames,
    mo,
    np,
    pd,
    segments,
    segments_by_category,
):
    def _get_matching(rows: pd.DataFrame, is_included: Callable) -> pd.DataFrame:
        """Keeps the rows whose (letter, harakah, madd) is accepted by the function."""
        return rows[[bool(is_included(*sound)) for sound in zip(rows["letter"], rows["harakah"], rows["madd"])]]


    def _pick(rows: pd.DataFrame, tracks: list[str], scramble: bool, max_count: int | None) -> pd.DataFrame:
        """Puts the rows in the order of the tracks (or in a random order), and keeps the first ones."""
        rows = pd.concat([rows[rows["track"] == track].sort_values("start_time", kind="stable") for track in tracks])
        if scramble:
            rows = rows.sample(frac=1)
        if rows.empty:
            raise ValueError("Nothing matches this sound in these tracks")
        return rows[:max_count]


    def _play(clips: list[np.ndarray]) -> mo.Html:
        return mo.audio(np.clip(np.concatenate(clips), -1, 1), rate=SAMPLE_RATE, normalize=False)


    def merge_segments(
        sound: str | Callable, tracks: list[str], scramble: bool = False, max_count: int | None = None
    ) -> mo.Html:
        """Audio player for all the segments of a sound, one after the other.

        `sound` is a category name, or a function of (letter, harakah, madd) that returns True for the
        segments to include. Empty values are NaN: test them with `pd.isna`. `max_count=None` means no limit.
        """
        rows = _get_matching(segments, sound) if callable(sound) else segments_by_category[sound]
        rows = _pick(rows, tracks, scramble, max_count)
        return _play(
            [
                audios[row.track][int(row.start_time * SAMPLE_RATE) : int(row.end_time * SAMPLE_RATE)]
                for row in rows.itertuples()
            ]
        )


    def merge_frames(
        sound: str | Callable, tracks: list[str], scramble: bool = False, max_count: int | None = None
    ) -> mo.Html:
        """Same as `merge_segments`, but with frames."""
        if callable(sound):
            labeled = frames[["letter", "harakah", "madd"]].notna().any(axis=1)
            rows = _get_matching(frames[labeled], sound)
        else:
            rows = frames[frames["category"] == sound]
        rows = _pick(rows, tracks, scramble, max_count)

        # Frames overlap, so only the 10 ms around the center are used. Otherwise each sound would be heard twice
        half_hop = MEL_SETTINGS["hop_length"] // 2
        centers = [(row.track, round(row.time * SAMPLE_RATE)) for row in rows.itertuples()]
        return _play([audios[track][max(center - half_hop, 0) : center + half_hop] for track, center in centers])

    return merge_frames, merge_segments


@app.cell(column=3, hide_code=True)
def _(mo):
    mo.md(r"""
    ## Cheat Sheet

    ### Pandas

    #### Table visualisation

    ```python
    df.head()                       # first rows
    df.shape                        # (rows, columns)
    df["a"].value_counts()          # count each value, like table(a) in R
    pd.crosstab(df["a"], df["b"])   # count each pair, like table(a, b) in R
    df.describe()                   # mean, min, max... of the numeric columns
    ```

    #### Table extraction

    ```python
    df[["a", "b"]]                        # some columns
    df[df["a"] == "x"]                    # rows that meet a condition
    df[df["a"] != "x"]                    # remove these rows
    df[(df["a"] == "x") & (df["n"] > 2)]  # and: &   or: |   not: ~
    df[df["a"].isin(["x", "y"])]          # one of several values
    df[df["b"].notna()]                   # not empty
    ```
    """)


if __name__ == "__main__":
    app.run()
