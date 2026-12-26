import marimo

__generated_with = "0.26.1"
app = marimo.App(width="columns")


@app.cell(column=0)
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from pathlib import Path

    import librosa
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    return Path, librosa, np, pd, plt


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
    return CATEGORIES, MIN_GAP, SAMPLE_RATE, TRACKS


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


@app.cell(column=1)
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


@app.cell(column=2)
def _(Path, mo):
    def play_audio(path: str | Path) -> mo.Html:
        """Audio player for an mp3 file."""
        return mo.audio(Path(path))

    return


if __name__ == "__main__":
    app.run()
