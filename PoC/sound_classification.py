import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(column=0, hide_code=True)
def _(mo):
    mo.md(r"""
    # Sound classification using MFCCs

    ## Main

    ### Data exploration
    """)


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from collections.abc import Callable

    import librosa
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    return Callable, librosa, np, pd, plt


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

    MADD_LETTERS = ("alif", "waw", "yaa")
    MAIN_THREE_HARAKAT = ("fathah", "dammah", "kasrah")

    SAMPLE_RATE = 22050
    # Arguments of librosa.feature.melspectrogram: 23 ms frames, every 10 ms
    MEL_SETTINGS = {"n_fft": 512, "hop_length": 220, "n_mels": 40, "fmin": 0, "fmax": 8000}
    # Minimum energy when converting to decibels (-60 dB)
    SILENCE_POWER = 1e-6
    MFCC_COUNT = 13
    MFCC_COLUMNS = [f"c{i}" for i in range(MFCC_COUNT)]
    NORMALIZED_MFCC_COLUMNS = [f"{column}_normalized" for column in MFCC_COLUMNS]
    DELTA_COLUMNS = [f"{column}_delta" for column in MFCC_COLUMNS]
    DELTA_DELTA_COLUMNS = [f"{column}_delta_delta" for column in MFCC_COLUMNS]
    FEATURE_COLUMNS = NORMALIZED_MFCC_COLUMNS + DELTA_COLUMNS + DELTA_DELTA_COLUMNS
    return (
        CATEGORIES,
        DELTA_COLUMNS,
        DELTA_DELTA_COLUMNS,
        FEATURE_COLUMNS,
        MADD_LETTERS,
        MAIN_THREE_HARAKAT,
        MEL_SETTINGS,
        MFCC_COLUMNS,
        MFCC_COUNT,
        MIN_GAP,
        NORMALIZED_MFCC_COLUMNS,
        SAMPLE_RATE,
        SILENCE_POWER,
        TRACKS,
    )


@app.cell
def _(TRACKS, load_tracks):
    segments, audios = load_tracks(TRACKS)
    return audios, segments


@app.cell
def _(segments):
    segments.columns


@app.cell
def _(audios, plt):
    _fig, _ax = plt.subplots(figsize=(10, 2))
    _ax.plot(audios["alhussary/alkawthar"])
    _fig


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
def _(
    DELTA_COLUMNS,
    DELTA_DELTA_COLUMNS,
    MFCC_COLUMNS,
    NORMALIZED_MFCC_COLUMNS,
    audios,
    get_frames,
    librosa,
    np,
    segments,
    segments_by_category,
    track_mfccs,
):
    frames = get_frames(audios, segments, segments_by_category)
    frames[MFCC_COLUMNS] = np.concatenate([track_mfccs(track) for track in audios])

    # Cepstral mean normalization: subtract from each frame the average of the labeled frames of its track
    _labeled = frames[["letter", "harakah", "madd"]].notna().any(axis=1)
    _averages = frames[_labeled].groupby("track")[MFCC_COLUMNS].mean()
    frames[NORMALIZED_MFCC_COLUMNS] = frames[MFCC_COLUMNS] - _averages.loc[frames["track"]].to_numpy()

    # Speed and acceleration of the MFCCs, fitted on 9 frames. They need no normalization: a constant has no speed
    frames[DELTA_COLUMNS] = np.concatenate([librosa.feature.delta(track_mfccs(track), axis=0) for track in audios])
    frames[DELTA_DELTA_COLUMNS] = np.concatenate(
        [librosa.feature.delta(track_mfccs(track), order=2, axis=0) for track in audios]
    )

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


@app.cell
def _(TRACKS, merge_frames, mo):
    _groups = {
        "alif + fathah": ("alif", "fathah"),
        "waw + dammah": ("waw", "dammah"),
        "yaa + kasrah": ("yaa", "kasrah"),
    }
    mo.vstack(
        [
            item
            for _name, (_madd, _harakah) in _groups.items()
            for item in (
                mo.md(f"All {_name} frames:"),
                merge_frames(
                    lambda letter, harakah, madd: madd == _madd or harakah == _harakah,
                    TRACKS,
                    scramble=True,
                ),
            )
        ]
    )


@app.cell(column=1, hide_code=True)
def _(mo):
    mo.md(r"""
    ## Vowel classification

    ### Without normalization

    #### Madd letters
    """)


@app.cell
def _(MADD_LETTERS, TRACKS, frame_mfccs, mo, np, plt, select_frames):
    _stacked = []

    _n = 40

    for _madd_letter in MADD_LETTERS:
        _stacked.append(mo.md(_madd_letter))
        _selected = select_frames(lambda letter, harakah, madd: madd == _madd_letter, TRACKS, _n)
        _mfcc_matrix = np.stack([frame_mfccs(frame.track, frame.center_time) for frame in _selected.itertuples()], axis=1)
        _plot = plt.matshow(_mfcc_matrix, origin="lower", cmap="coolwarm", vmin=-50, vmax=50)
        _stacked.append(_plot)

    mo.vstack(_stacked)


@app.cell
def _(mo, plot_frames_pca_2d):
    _pca = plot_frames_pca_2d(lambda row: row.madd)
    mo.vstack([_pca["figure"], _pca["info"]])


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Harakat
    """)


@app.cell
def _(MAIN_THREE_HARAKAT, TRACKS, frame_mfccs, mo, np, plt, select_frames):
    _stacked = []

    _n = 40

    for _harakah in MAIN_THREE_HARAKAT:
        _stacked.append(mo.md(_harakah))
        _selected = select_frames(lambda letter, harakah, madd: harakah == _harakah, TRACKS, _n)
        _mfcc_matrix = np.stack([frame_mfccs(frame.track, frame.center_time) for frame in _selected.itertuples()], axis=1)
        _plot = plt.matshow(_mfcc_matrix, origin="lower", cmap="coolwarm", vmin=-50, vmax=50)
        _stacked.append(_plot)

    mo.vstack(_stacked)


@app.cell
def _(MAIN_THREE_HARAKAT, mo, plot_frames_pca_2d):
    _pca = plot_frames_pca_2d(lambda row: row.harakah if row.harakah in MAIN_THREE_HARAKAT else None)
    mo.vstack([_pca["figure"], _pca["info"]])


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    #### Combined madd letters and harakat
    """)


@app.cell
def _(mo, plot_frames_pca_2d):
    _groups = {
        "alif": "alif + fathah", "fathah": "alif + fathah",
        "waw": "waw + dammah", "dammah": "waw + dammah",
        "yaa": "yaa + kasrah", "kasrah": "yaa + kasrah",
    }
    _pca = plot_frames_pca_2d(lambda row: _groups.get(row.madd) or _groups.get(row.harakah))
    mo.vstack([_pca["figure"], _pca["info"]])


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    PCA has no access to the row labels, and reducing the data to two dimensions loses a lot of information. Yet the categories still look well separated, with only slight overlap.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### With normalization
    """)


@app.cell
def _(MAIN_THREE_HARAKAT, NORMALIZED_MFCC_COLUMNS, mo, plot_frames_pca_2d):
    # The same 3 plots, with the normalized MFCCs
    _groups = {
        "alif": "alif + fathah", "fathah": "alif + fathah",
        "waw": "waw + dammah", "dammah": "waw + dammah",
        "yaa": "yaa + kasrah", "kasrah": "yaa + kasrah",
    }
    _plots = {
        "Madd letters": lambda row: row.madd,
        "Harakat": lambda row: row.harakah if row.harakah in MAIN_THREE_HARAKAT else None,
        "Combined": lambda row: _groups.get(row.madd) or _groups.get(row.harakah),
    }
    mo.vstack(
        [
            item
            for _name, _get_label in _plots.items()
            for item in (
                mo.md(f"**{_name}, normalized:**"),
                plot_frames_pca_2d(_get_label, NORMALIZED_MFCC_COLUMNS)["figure"],
            )
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### With normalization, deltas and delta-deltas
    """)


@app.cell
def _(FEATURE_COLUMNS, MAIN_THREE_HARAKAT, mo, plot_frames_pca_2d):
    # The same 3 plots, with all 39 features
    _groups = {
        "alif": "alif + fathah", "fathah": "alif + fathah",
        "waw": "waw + dammah", "dammah": "waw + dammah",
        "yaa": "yaa + kasrah", "kasrah": "yaa + kasrah",
    }
    _plots = {
        "Madd letters": lambda row: row.madd,
        "Harakat": lambda row: row.harakah if row.harakah in MAIN_THREE_HARAKAT else None,
        "Combined": lambda row: _groups.get(row.madd) or _groups.get(row.harakah),
    }
    mo.vstack(
        [
            item
            for _name, _get_label in _plots.items()
            for item in (
                mo.md(f"**{_name}, 39 features:**"),
                plot_frames_pca_2d(_get_label, FEATURE_COLUMNS)["figure"],
            )
        ]
    )


@app.cell(column=2, hide_code=True)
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
        if has_vowel: # If the row had a consonant and a vowel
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
                        "center_time": times,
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
                & (frames["center_time"] >= row.start_time)
                & (frames["center_time"] < row.end_time)
            )

        for row in segments.itertuples():
            frames.loc[is_inside(row), details] = [getattr(row, column) for column in details]
        for category, rows in segments_by_category.items():
            for row in rows.itertuples():
                frames.loc[is_inside(row), "category"] = category
        return frames

    return (get_frames,)


@app.cell
def _(
    MEL_SETTINGS,
    MFCC_COUNT,
    SAMPLE_RATE,
    SILENCE_POWER,
    audios,
    librosa,
    np,
):
    def _to_mfccs(samples: np.ndarray, center: bool) -> np.ndarray:
        power = librosa.feature.melspectrogram(y=samples, sr=SAMPLE_RATE, center=center, **MEL_SETTINGS)
        decibels = librosa.power_to_db(power, amin=SILENCE_POWER, top_db=None)
        return librosa.feature.mfcc(S=decibels, n_mfcc=MFCC_COUNT).T


    def frame_mfccs(track: str, time: float) -> np.ndarray:
        """Returns the MFCCs of the frame centered on `time` (s)."""
        center = round(time * SAMPLE_RATE)
        # Zeros on both sides, so that the first and last frames are complete
        padded = np.pad(audios[track], MEL_SETTINGS["n_fft"] // 2)
        return _to_mfccs(padded[center : center + MEL_SETTINGS["n_fft"]], center=False)[0]


    def track_mfccs(track: str) -> np.ndarray:
        """Returns the MFCCs of all the frames of a track at once: (frames, 13)."""
        return _to_mfccs(audios[track], center=True)

    return frame_mfccs, track_mfccs


@app.cell(column=3, hide_code=True)
def _(mo):
    mo.md(r"""
    ## UI and Debugging
    """)


@app.cell
def _(SAMPLE_RATE, audios, mo, np):
    def play_track(track: str, start: float = 0, end: float | None = None) -> mo.Html:
        """Audio player for a track, or only for the part between two times (s)."""
        end_sample = None if end is None else int(end * SAMPLE_RATE)
        samples = audios[track][int(start * SAMPLE_RATE) : end_sample]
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


    def _find_frames(sound: str | Callable) -> pd.DataFrame:
        if callable(sound):
            labeled = frames[["letter", "harakah", "madd"]].notna().any(axis=1)
            return _get_matching(frames[labeled], sound)
        return frames[frames["category"] == sound]


    def select_frames(sound: str | Callable, tracks: list[str], n: int) -> pd.DataFrame:
        """Returns `n` different random frames of a sound (all of them if there are fewer)."""
        return _pick(_find_frames(sound), tracks, scramble=True, max_count=n)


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
        rows = _pick(_find_frames(sound), tracks, scramble, max_count)

        # Frames overlap, so only the 10 ms around the center are used. Otherwise each sound would be heard twice
        half_hop = MEL_SETTINGS["hop_length"] // 2
        centers = [(row.track, round(row.center_time * SAMPLE_RATE)) for row in rows.itertuples()]
        return _play([audios[track][max(center - half_hop, 0) : center + half_hop] for track, center in centers])

    return merge_frames, merge_segments, select_frames


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### What `plot_frames_pca_2d` does

    1. **Group:** call `get_label` on every frame, and keep only the frames that got a group.
    2. **Take the chosen columns** of these frames (`columns`): by default the 13 original MFCCs.
    3. **Standardize** each column (z-score: zero mean, unit variance) over these frames, so that the columns that vary the most (like `c0`) don't dominate the variance.
    4. **PCA** (unsupervised, computed with SVD): project the columns onto the 2 principal components, the orthogonal directions of maximum variance.
    5. **Draw:** one point per frame, one color per group, one shape per track.
    """)


@app.cell
def _(Callable, MFCC_COLUMNS, TRACKS, frames, np, pd, plt):
    def plot_frames_pca_2d(get_label: Callable, columns: list[str] = MFCC_COLUMNS) -> dict:
        """Reduces columns of `frames` to 2 features with PCA, and draws the frames with one color per group.

        `get_label` takes a row of `frames` and returns the name of its group, or None (or NaN) to leave it out.
        `columns` are the numeric columns to use, for example MFCC_COLUMNS or NORMALIZED_MFCC_COLUMNS.
        Returns the figure, the table of points, and some info such as the share of information lost.
        """
        labels = pd.Series([get_label(row) for row in frames.itertuples()], index=frames.index, dtype=object)
        included = labels.notna()
        if not included.any():
            raise ValueError("No frame was given a group")
        points = frames[included].assign(label=labels[included])
        values = frames.loc[included, columns].to_numpy()

        # Standardize each column (z-score: zero mean, unit variance) over the included frames,
        # so that the columns that vary the most (like c0) don't dominate the variance
        scaled = (values - values.mean(axis=0)) / values.std(axis=0)

        # Unsupervised PCA (computed with SVD): project the columns onto the 2 principal components,
        # the orthogonal directions of maximum variance
        _, spreads, directions = np.linalg.svd(scaled, full_matrices=False)
        points[["feature_1", "feature_2"]] = scaled @ directions[:2].T
        shares = spreads**2 / (spreads**2).sum()
        lost = 1 - shares[:2].sum()

        colors = dict(zip(points["label"].unique(), plt.get_cmap("tab10").colors))
        markers = dict(zip(TRACKS, "ox"))
        fig, ax = plt.subplots(figsize=(9, 6))
        for (label, track), group in points.groupby(["label", "track"], sort=False):
            ax.scatter(
                group["feature_1"], group["feature_2"], s=16, alpha=0.7,
                color=colors[label], marker=markers[track], label=f"{label} ({track})",
            )
        ax.set(
            title=f"{lost:.0%} of information lost after PCA",
            xlabel=f"Feature 1 ({shares[0]:.0%} information kept)",
            ylabel=f"Feature 2 ({shares[1]:.0%} information kept)",
        )
        ax.legend()
        plt.close(fig)

        return {
            "figure": fig,
            "points": points,
            "info": {
                "information lost": f"{lost:.1%}",
                "information kept by each feature": [f"{share:.1%}" for share in shares[:2]],
                "frames": len(points),
                "frames per group": points["label"].value_counts().to_dict(),
            },
        }

    return (plot_frames_pca_2d,)


@app.cell(column=4, hide_code=True)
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

    ### Matplotlib

    ```python
    # Draw a matrix as a spectrogram: blue is negative, red is positive
    plt.matshow(m, origin="lower", cmap="coolwarm", vmin=-50, vmax=50)
    ```
    """)


if __name__ == "__main__":
    app.run()
