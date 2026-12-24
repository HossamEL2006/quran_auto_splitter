import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Finding sounds with spectrogram kernels

    A **kernel** is the spectrogram of one short clip. It slides along the spectrogram of a whole
    track, and at each position we measure how similar the two are. If the idea works, the curve
    rises wherever the same sound is recited.

    ## Reading the score

    The score goes from **-1** to **1**. 1 means the same spectrogram shape, 0 means unrelated, and
    -1 means the opposite shape. The average level of both pieces is subtracted and their strength is
    normalized, so a loud passage does not score high just for being loud.

    The score is drawn at the **center** of the kernel's position. A **dot** marks the place a kernel
    was cut from: it scores about 1 there because it matches itself, so ignore that peak.

    The panels can also show only the **average of the selected curves**. The dots then mark where each
    selected kernel was cut from, and the average is a little too high there for the same reason.

    ## The kernel types

    | Type | What it contains | Why it is here |
    | :--- | :--- | :--- |
    | **Consonant + fathah** | A whole clip with both sounds, like "wa" or "ja" | Shows how much the consonant disturbs the match |
    | **Fathah** | A whole clip labeled with only the vowel. Its start can still carry a trace of the previous consonant | The plain version |
    | **Fathah, trimmed** | The same clips, without their first 30% | Tries to remove that trace |
    | **Madd-alif, full** | A whole long "aa", about 0.5 to 1.6 s | Asks for a long "a", so it also covers the neighbors of a short one |
    | **Madd-alif, short** | The middle 100 ms of the same clips | Asks for "an *a* here", with better timing |

    A fathah and a madd-alif are nearly the same sound, so a short kernel is expected to react to
    both. What differs is the duration, which may show in how long the curve stays high.

    ## The average spectrum

    The spectrogram gives the energy of each frequency band over time. Averaging each band over the
    whole track gives one value per band: the **average spectrum**. It describes what is common to
    the entire recording, such as the reciter's voice, the microphone and the room.

    Because every sound shares it, two unrelated sounds still look alike and get a score of about 0.5.
    Subtracting it from the track and from the kernels keeps only what makes each moment *different
    from the average*, and unrelated sounds then score about 0. The switch below turns this on and off.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Curves
    """)


@app.cell
def _(mo):
    subtract_average_switch = mo.ui.switch(value=True, label="Subtract the average spectrum")
    time_range = mo.ui.range_slider(
        start=0, stop=42, step=0.5, value=[0, 42], label="Time range (s)", show_value=True, full_width=True
    )
    show_mean_switch = mo.ui.switch(label="Show only the average of the selected curves")
    return show_mean_switch, subtract_average_switch, time_range


@app.cell
def _(full_range, mo):
    # Only the first curve of each type is visible at the start
    get_visible, set_visible = mo.state(
        {
            (kernel_type, kernel["name"]): i == 0
            for kernel_type, type_kernels in full_range["kernels"].items()
            for i, kernel in enumerate(type_kernels)
        }
    )
    return get_visible, set_visible


@app.cell
def _(full_range, mo, set_visible):
    def _curve_switch(kernel_type: str, name: str, is_on: bool) -> mo.ui.switch:
        return mo.ui.switch(
            value=is_on,
            label=name,
            on_change=lambda value: set_visible(lambda visible: {**visible, (kernel_type, name): value}),
        )


    # Not a mo.ui.dictionary: it loses clicks made while the plots are being redrawn, because
    # marimo keeps only the last pending update of a dictionary
    curve_switches = {
        kernel_type: [
            _curve_switch(kernel_type, kernel["name"], i == 0) for i, kernel in enumerate(type_kernels)
        ]
        for kernel_type, type_kernels in full_range["kernels"].items()
    }
    return (curve_switches,)


@app.cell
def _(
    KERNEL_COLORS,
    curve_switches,
    mo,
    show_mean_switch,
    subtract_average_switch,
    time_range,
):
    _curve_panel = mo.hstack(
        [
            mo.vstack(
                [
                    mo.md(f'<span style="color: {KERNEL_COLORS[kernel_type]}">■</span> **{kernel_type}**'),
                    *switches,
                ]
            )
            for kernel_type, switches in curve_switches.items()
        ],
        widths="equal",
        wrap=True,
    )
    controls = mo.vstack([subtract_average_switch, show_mean_switch, time_range, _curve_panel])
    controls
    return (controls,)


@app.cell
def _(
    compute_scores,
    full_range,
    get_visible,
    plot_ranges,
    show_mean_switch,
    subtract_average_switch,
    time_range,
):
    plot_ranges(
        [full_range],
        [compute_scores(full_range, subtract_average_switch.value)],
        get_visible(),
        time_range.value,
        show_mean_switch.value,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **What the "Subtract the average spectrum" switch does**

    In a voice recording, low frequencies are usually strong and high ones weak, whatever the letter.
    This shared shape makes different sounds look alike.

    - **On:** for each band, its average over the whole track is subtracted. What remains says how much
      stronger or weaker than usual the band is at that moment, so the sounds are easier to tell apart.
    - **Off:** the spectrograms are compared as they are, so even unrelated sounds get a high score.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **How these curves were made**

    1. Tracks and clips are turned into mel-spectrograms in dB (80 bands, up to 8 kHz).
    2. If the switch is on, each band's average over the whole track is subtracted from the track. A
       kernel uses the average of the track it was cut from.
    3. The kernel slides along the track one frame (about 12 ms) at a time. At each position, it is
       compared with the **window**: the part of the track it covers, which has the same size.
    4. Before comparing, the kernel and the window are normalized separately, in the same way:
        - Take the average of all the cells (every band, every frame), which gives one number, and
          subtract it from every cell. This removes the overall loudness.
        - Divide every cell by the square root of the sum of the squared cells. This removes the
          difference between strong and weak contrast.
    5. Each kernel cell is multiplied by the window cell at the same place, and the sum of these products
       is the score. It is drawn at the center of the window.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Two different averages are subtracted**

    - **Over the entire track** (step 2, only if the switch is on): one number per band. It takes into
      account the usual shape of the voice and of the recording.
    - **Over the window** (step 4, always): a single number for all the bands together, computed again at
      each position. It takes into account how loud the recitation is at that moment. The kernel's own
      average is subtracted in the same way.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Same experiment, limited to 0-1024 Hz

    The clips and the steps are the same, but the spectrograms use the settings of the "Cropped"
    spectrogram in `spectograms.ipynb` and `alhussary_annahl78.ipynb`: 128 bands between 0 and 1024 Hz,
    with a frame twice as long (93 ms) and a step twice as long (23 ms).

    The controls below are the same as above: changing one changes both experiments.
    """)


@app.cell
def _(controls):
    controls


@app.cell
def _(
    compute_scores,
    get_visible,
    low_range,
    plot_ranges,
    show_mean_switch,
    subtract_average_switch,
    time_range,
):
    plot_ranges(
        [low_range],
        [compute_scores(low_range, subtract_average_switch.value)],
        get_visible(),
        time_range.value,
        show_mean_switch.value,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Same experiment, one frequency range at a time

    The spectrograms and kernels of the first experiment are cut into 5 groups of 16 mel bands, like in
    `spectograms.ipynb`. Only the frequency range changes, so the curves can be compared directly with
    the first ones. The bands outside a range are removed instead of being set to 0: cells that are 0
    everywhere would look the same in every sound.

    **What the switch subtracts here:** only the averages of the bands inside the range. Each band has its
    own average over the track, so these are the same numbers as in the full spectrogram. The average over
    the window (step 4) does change: it is computed only from the bands inside the range.

    The controls are the same as above.
    """)


@app.cell
def _(controls):
    controls


@app.cell
def _(
    compute_scores,
    get_visible,
    plot_ranges,
    range_experiments,
    show_mean_switch,
    subtract_average_switch,
    time_range,
):
    plot_ranges(
        range_experiments,
        [compute_scores(experiment, subtract_average_switch.value) for experiment in range_experiments],
        get_visible(),
        time_range.value,
        show_mean_switch.value,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Data and settings
    """)


@app.cell
def _():
    import librosa
    import librosa.display
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    return librosa, np, pd, plt


@app.cell
def _():
    TRACKS = ["alhussary/alkawthar", "alhussary/annahl78"]

    # Change the seed to draw other clips
    RANDOM_SEED = 0
    CLIPS_PER_TYPE = 5

    TRIMMED_START = 0.3  # fraction of the clip
    SHORT_KERNEL = 0.1  # seconds

    SAMPLE_RATE = 22050
    # Arguments of librosa.feature.melspectrogram
    FULL_RANGE = {"n_fft": 1024, "hop_length": 256, "n_mels": 80, "fmin": 0, "fmax": 8000}
    LOW_RANGE = {"n_fft": 2048, "hop_length": 512, "n_mels": 128, "fmin": 0, "fmax": 1024}
    RANGE_COUNT = 5
    # Energy below this is treated as silence (-60 dB)
    SILENCE_POWER = 1e-6
    return (
        CLIPS_PER_TYPE,
        FULL_RANGE,
        LOW_RANGE,
        RANDOM_SEED,
        RANGE_COUNT,
        SAMPLE_RATE,
        SHORT_KERNEL,
        SILENCE_POWER,
        TRACKS,
        TRIMMED_START,
    )


@app.cell
def _():
    KERNEL_COLORS = {
        "Consonant + fathah": "#257de0",
        "Fathah": "#ec4647",
        "Fathah, trimmed": "#00b894",
        "Madd-alif, full": "#f2a600",
        "Madd-alif, short": "#6a4ce2",
    }
    MEAN_COLOR = "#191919"
    # One per clip, so that curves of the same type can be told apart
    LINE_STYLES = ["-", "--", ":", "-.", (0, (6, 1, 1, 1, 1, 1))]
    return KERNEL_COLORS, LINE_STYLES, MEAN_COLOR


@app.cell
def _(SAMPLE_RATE, TRACKS, librosa, mo, pd):
    tracks = {}
    for _track in TRACKS:
        _dir = mo.notebook_dir() / "data" / _track
        _labels = pd.read_csv(_dir / f"{_dir.name}_phonemes.csv")
        _labels["track"] = _track
        _labels["clip_path"] = [_dir / path for path in _labels["audio_path"]]
        _audio, _ = librosa.load(_dir / f"{_dir.name}.mp3", sr=SAMPLE_RATE)
        tracks[_track] = {"labels": _labels, "audio": _audio}
    return (tracks,)


@app.cell
def _(CLIPS_PER_TYPE, RANDOM_SEED, pd, tracks):
    _labels = pd.concat([track["labels"] for track in tracks.values()], ignore_index=True)
    _is_fathah = _labels["harakah"] == "fathah"
    _has_letter = _labels["letter"].notna()


    def _pick(rows: pd.DataFrame) -> pd.DataFrame:
        return rows.sample(CLIPS_PER_TYPE, random_state=RANDOM_SEED)


    consonant_fathah_clips = _pick(_labels[_is_fathah & _has_letter])
    fathah_clips = _pick(_labels[_is_fathah & ~_has_letter])
    alif_clips = _pick(_labels[_labels["madd"] == "alif"])
    return alif_clips, consonant_fathah_clips, fathah_clips


@app.cell
def _(FULL_RANGE, LOW_RANGE, RANGE_COUNT, prepare, split_ranges):
    full_range = prepare(FULL_RANGE)
    low_range = prepare(LOW_RANGE)
    range_experiments = split_ranges(full_range, RANGE_COUNT)
    return full_range, low_range, range_experiments


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Functions
    """)


@app.cell
def _(
    SHORT_KERNEL,
    TRIMMED_START,
    alif_clips,
    consonant_fathah_clips,
    fathah_clips,
    make_kernels,
    mel_spectrogram,
    tracks,
):
    def _trim(duration: float) -> tuple[float, float]:
        return duration * TRIMMED_START, duration


    def _middle(duration: float) -> tuple[float, float]:
        return (duration - SHORT_KERNEL) / 2, (duration + SHORT_KERNEL) / 2


    def prepare(settings: dict) -> dict:
        """Compute the spectrograms of the tracks and of the kernels with the given settings."""
        return {
            "settings": settings,
            "spectrograms": {
                name: mel_spectrogram(track["audio"], settings) for name, track in tracks.items()
            },
            "kernels": {
                "Consonant + fathah": make_kernels(consonant_fathah_clips, settings),
                "Fathah": make_kernels(fathah_clips, settings),
                "Fathah, trimmed": make_kernels(fathah_clips, settings, _trim),
                "Madd-alif, full": make_kernels(alif_clips, settings),
                "Madd-alif, short": make_kernels(alif_clips, settings, _middle),
            },
        }

    return (prepare,)


@app.cell
def _(librosa):
    def split_ranges(experiment: dict, count: int) -> list[dict]:
        """Cut the mel bands into `count` equal groups, from the lowest to the highest."""
        settings = experiment["settings"]
        size = settings["n_mels"] // count
        limits = librosa.mel_frequencies(count + 1, fmin=settings["fmin"], fmax=settings["fmax"])

        ranges = []
        for i in range(count):
            bands = slice(i * size, (i + 1) * size)
            ranges.append(
                {
                    "settings": {**settings, "n_mels": size, "fmin": limits[i], "fmax": limits[i + 1]},
                    "spectrograms": {
                        track: spectrogram[bands]
                        for track, spectrogram in experiment["spectrograms"].items()
                    },
                    "kernels": {
                        kernel_type: [
                            {**kernel, "spectrogram": kernel["spectrogram"][bands]}
                            for kernel in type_kernels
                        ]
                        for kernel_type, type_kernels in experiment["kernels"].items()
                    },
                }
            )
        return ranges

    return (split_ranges,)


@app.cell
def _(SAMPLE_RATE, SILENCE_POWER, librosa, np):
    def mel_spectrogram(audio: np.ndarray, settings: dict) -> np.ndarray:
        """Mel-spectrogram in dB. Frame `i` covers `n_fft` samples starting from `i * hop_length`."""
        # Without center=False, librosa pads the audio with zeros, which would add
        # artificial silence to both ends of a short clip
        power = librosa.feature.melspectrogram(y=audio, sr=SAMPLE_RATE, center=False, **settings)
        return librosa.power_to_db(power, amin=SILENCE_POWER, top_db=None)

    return (mel_spectrogram,)


@app.cell
def _(SAMPLE_RATE, librosa, mel_spectrogram, pd):
    def make_kernels(clips: pd.DataFrame, settings: dict, crop=None) -> list[dict]:
        """`crop` takes the clip's duration and returns the start and end to keep, in seconds."""
        kernels = []
        for clip in clips.itertuples():
            audio, _ = librosa.load(clip.clip_path, sr=SAMPLE_RATE)
            duration = len(audio) / SAMPLE_RATE
            start, end = crop(duration) if crop else (0, duration)
            audio = audio[round(start * SAMPLE_RATE) : round(end * SAMPLE_RATE)]
            kernels.append(
                {
                    "name": f"{clip.track.split('/')[-1]} #{clip.phoneme_id}",
                    "track": clip.track,
                    "center_time": clip.start_time + (start + end) / 2,
                    "spectrogram": mel_spectrogram(audio, settings),
                }
            )
        return kernels

    return (make_kernels,)


@app.cell
def _(SAMPLE_RATE, np):
    def match_scores(
        kernel: np.ndarray, spectrogram: np.ndarray, settings: dict
    ) -> tuple[np.ndarray, np.ndarray]:
        """Slide `kernel` along `spectrogram`. Returns the center time and the score of each position."""
        width = kernel.shape[1]
        kernel = kernel - kernel.mean()
        kernel = kernel / np.linalg.norm(kernel)

        windows = np.lib.stride_tricks.sliding_window_view(spectrogram, width, axis=1)
        # The kernel sums to 0, so the mean of the window does not change this product
        products = np.einsum("fnw,fw->n", windows, kernel)

        # Norm of each window once its mean is removed
        ones = np.ones(width)
        sums = np.convolve(spectrogram.sum(axis=0), ones, mode="valid")
        square_sums = np.convolve((spectrogram**2).sum(axis=0), ones, mode="valid")
        norms = np.sqrt(np.maximum(square_sums - sums**2 / kernel.size, 1e-6))

        hop_length = settings["hop_length"]
        kernel_samples = (width - 1) * hop_length + settings["n_fft"]
        times = (np.arange(len(products)) * hop_length + kernel_samples / 2) / SAMPLE_RATE
        return times, products / norms

    return (match_scores,)


@app.cell
def _(match_scores):
    def compute_scores(experiment: dict, subtract_average: bool) -> dict:
        """scores[track][kernel type] is a list of (kernel, curve)."""
        spectrograms = experiment["spectrograms"]
        averages = {
            track: spectrogram.mean(axis=1, keepdims=True) if subtract_average else 0
            for track, spectrogram in spectrograms.items()
        }
        return {
            track: {
                kernel_type: [
                    (
                        kernel,
                        match_scores(
                            kernel["spectrogram"] - averages[kernel["track"]],
                            spectrogram - averages[track],
                            experiment["settings"],
                        ),
                    )
                    for kernel in type_kernels
                ]
                for kernel_type, type_kernels in experiment["kernels"].items()
            }
            for track, spectrogram in spectrograms.items()
        }

    return (compute_scores,)


@app.cell
def _(
    KERNEL_COLORS,
    LINE_STYLES,
    MEAN_COLOR,
    SAMPLE_RATE,
    librosa,
    mo,
    np,
    plt,
    tracks,
):
    def draw_track(
        top: plt.Axes,
        bottom: plt.Axes,
        track: str,
        experiment: dict,
        track_scores: dict,
        visible: dict,
        time_range: list[float],
        show_mean: bool,
    ) -> None:
        """Draw the spectrogram on `top` and the curves on `bottom`."""
        labels = tracks[track]["labels"]
        spectrogram = experiment["spectrograms"][track]
        settings = experiment["settings"]
        frame_starts = np.arange(spectrogram.shape[1]) * settings["hop_length"]
        frame_times = (frame_starts + settings["n_fft"] / 2) / SAMPLE_RATE

        librosa.display.specshow(
            spectrogram,
            x_coords=frame_times,
            x_axis="time",
            y_axis="mel",
            sr=SAMPLE_RATE,
            fmin=settings["fmin"],
            fmax=settings["fmax"],
            cmap="magma",
            ax=top,
        )
        top.set(title=f"{track}, {settings['fmin']:.0f}-{settings['fmax']:.0f} Hz", xlabel="")

        segments = {
            "labeled fathah": (labels[labels["harakah"] == "fathah"], "0.9"),
            "labeled madd-alif": (labels[labels["madd"] == "alif"], "0.75"),
        }
        for name, (rows, gray) in segments.items():
            for i, row in enumerate(rows.itertuples()):
                bottom.axvspan(
                    row.start_time, row.end_time, color=gray, lw=0, label=name if i == 0 else None
                )

        # (label, color, line style, times, values, kernels used)
        curves = [
            (f"{kernel_type}: {kernel['name']}", KERNEL_COLORS[kernel_type], style, times, values, [kernel])
            for kernel_type, type_scores in track_scores.items()
            for (kernel, (times, values)), style in zip(type_scores, LINE_STYLES)
            if visible[kernel_type, kernel["name"]]
        ]
        if show_mean and curves:
            # Kernels of different lengths give curves with different times. The average is only
            # drawn where all of them exist
            resampled = [
                np.interp(frame_times, times, values, left=np.nan, right=np.nan)
                for *_, times, values, _ in curves
            ]
            kernels = [kernel for *_, curve_kernels in curves for kernel in curve_kernels]
            label = f"Average of the selected curves ({len(curves)})"
            curves = [(label, MEAN_COLOR, "-", frame_times, np.mean(resampled, axis=0), kernels)]

        for label, color, style, times, values, kernels in curves:
            bottom.plot(times, values, color=color, linestyle=style, linewidth=1.5, label=label)
            origins = [kernel["center_time"] for kernel in kernels if kernel["track"] == track]
            bottom.plot(origins, np.interp(origins, times, values), "o", color=color, markeredgecolor="white")

        bottom.axhline(0, color="0.5", linewidth=0.8)
        start, end = time_range
        if start < frame_times[-1]:
            end = min(end, frame_times[-1])
        bottom.set(xlim=(start, end), ylim=(-1, 1.05), ylabel="Score")


    def plot_ranges(
        experiments: list[dict],
        scores: list[dict],
        visible: dict,
        time_range: list[float],
        show_mean: bool,
    ) -> mo.Html:
        """One figure per track, with the experiments below each other. `scores` has one item per experiment."""
        figures = []
        for track in tracks:
            with plt.style.context("default"):
                # marimo doubles the dpi, and the default 100 makes each redraw take several seconds
                fig, axes = plt.subplots(
                    2 * len(experiments),
                    1,
                    figsize=(18, 8 if len(experiments) == 1 else 5 * len(experiments)),
                    dpi=50,
                    sharex=True,
                    height_ratios=[1, 1.4] * len(experiments),
                    layout="constrained",
                )
                for i, (experiment, experiment_scores) in enumerate(zip(experiments, scores)):
                    draw_track(
                        axes[2 * i],
                        axes[2 * i + 1],
                        track,
                        experiment,
                        experiment_scores[track],
                        visible,
                        time_range,
                        show_mean,
                    )
                axes[-1].set_xlabel("Time (s)")
                axes[-1].legend(
                    loc="upper left", bbox_to_anchor=(0, -0.12), ncols=4, frameon=False
                )
            # Stops marimo and pyplot from keeping every redrawn figure open
            plt.close(fig)
            figures.append(fig)
        return mo.vstack(figures)

    return (plot_ranges,)


if __name__ == "__main__":
    app.run()
