import marimo

__generated_with = "0.26.1"
app = marimo.App()


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # MFCCs
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Theory
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Definition
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Mel-Frequency Cepstral Coefficients (MFCCs)** are coefficients that make up a Mel-Frequency Cepstrum (MFC). They are commonly used as features in speech recognition systems.

    A cepstrum is a "spectrum-of-a-spectrum". It (or more precisely, its "Mel" version) approximates the human auditory system's response more closely than the normal spectrogram.

    Given a signal $x$ (on the time domain), the cepstrum is defined as the inverse Fourier transform of the natural log of its Fourier transform magnitude*
    $$
    c(q) = \mathcal F^{-1}\{\log|\mathcal F\{x\}|\}(q)
    $$

    *the actual algorithms that compute the MFCCs vary a little bit, but the general idea is the same (we'll see exactly what changes later, in the code)
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Intuition
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To understand why the cepstrum is so effective for speech, it helps to look at how humans produce sound.

    In the source-filter model of speech production, air pushed from the lungs causes the vocal cords to vibrate, generating a raw excitation signal $e(t)$ (the source) whose fundamental frequency determines pitch.

    This raw sound then travels through the vocal tract—the throat, mouth, and nasal cavities—which acts as an acoustic resonant filter with impulse response $h(t)$ shaped by the position of the tongue, lips, and jaw.

    Physically, passing the excitation through this filter corresponds to a convolution in the time domain:

    $$
    x(t)=(e*h)(t)
    $$
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This is why Oppenheim and Schafer's 1968 paper ("Homomorphic Analysis of Speech") starts by stating:

    "IT IS GENERALLY accepted that a reasonable model for the speech waveform consists of a convolution of components representing the contributions of vocal cord timing, glottal pulse, and vocal tract impulse response. Both for speech bandwidth compression and for basic studies of the nature of the speech wave, it is desirable to isolate the effects of each of these components."
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Our goal now is to separate $e$ and $h$, since only $h$ interests us.

    As we can see in the formula, the first step is to take the Fourier transform of $x$. By the convolution theorem

    $$
    \mathcal F\{x\}(f) = \mathcal F\{(e*h)\}(f) = \mathcal F\{e\}(f) \cdot \mathcal F\{h\}(f)
    $$

    Then, we take the norm, then the natural logarithm of both sides, and we get

    $$
    \log|\mathcal F\{x\}(f)| = \log|\mathcal F\{e\}(f) \cdot \mathcal F\{h\}(f)| = \log|\mathcal F\{e\}(f)| + \log|\mathcal F\{h\}(f)|
    $$
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    And there we go! We have successfully separated the $e$ and $h$ parts. And since $\log|\mathcal F\{e\}|$ generally varies much faster than $\log|\mathcal F\{h\}|$ (the first has a narrow bump at each harmonic of the voice, the second is a smooth curve), taking the "spectrum" of the current $\log|\mathcal F\{x\}(f)|$ spectrum will allow us to separate $h$ from $e$. This spectrum-of-a-spectrum is exactly the definition of a cepstrum.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Fun fact: "Spec" spelled backwards is "cepS", that's why these spectrums-of-spectrums are called "cepstrums".

    And scientists didn't stop here! They named the new "frequency" axis of cepstrums "quefrencies". They named the "harmonics" "rahmonics". And they named the act of "filtering" the different "frequencies" "liftering" the different "quefrencies".
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Now let's get some more intuition using Python.
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Code by hand
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 1. Frame selection

    The clip is the alif madd of **ٱلْأَبْصَٰرَ** (An-Nahl 78). Two things make it a good example:

    - It follows a ص, so it is a heavy (*mufakhkham*) "aa".
    - The voice is low there (roughly 115 to 155 Hz). The harmonics are close together, so the fast ripple of
      $e$ is easy to tell apart from the slow curve of $h$.

    The clip lasts one second and its pitch moves, so we keep a frame of $N = 512$ samples. At
    $f_s = 16000$ Hz that is 32 ms: long enough for about 5 vibrations of the vocal cords, short enough for
    the mouth to be nearly still.
    """)


@app.cell
def _(librosa, mo):
    SAMPLE_RATE = 16000
    N = 512
    FRAME_START = 0.15  # seconds

    clip, _ = librosa.load("PoC/data/alhussary/annahl78/phoneme_audios/078_a-madd.mp3", sr=SAMPLE_RATE)
    _start = int(FRAME_START * SAMPLE_RATE)
    frame = clip[_start : _start + N]

    mo.audio(clip, rate=SAMPLE_RATE)
    return FRAME_START, N, SAMPLE_RATE, clip, frame


@app.cell(hide_code=True)
def _(COLORS, FRAME_START, N, SAMPLE_RATE, clip, frame, np, plt):
    _fig, (_top, _bottom) = plt.subplots(2, 1, figsize=(10, 4.5), layout="constrained")
    _top.plot(np.arange(len(clip)) / SAMPLE_RATE, clip, color=COLORS["original"], linewidth=0.5)
    _top.axvspan(FRAME_START, FRAME_START + N / SAMPLE_RATE, color=COLORS["kept"], alpha=0.4)
    _top.set(title="The whole clip, with the frame highlighted", xlabel="Time (s)")
    _bottom.plot(np.arange(N) / SAMPLE_RATE * 1000, frame, color=COLORS["kept"])
    _bottom.set(title="The frame", xlabel="Time (ms)")
    _fig


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 2. Window and Fourier transform

    Cutting a frame creates abrupt edges, which add frequencies that are not in the voice. The Hann window
    $w$ fades both ends to 0. Then we take the discrete Fourier transform:

    Windowing :

    $$
    w[n] = \frac12\left(1 - \cos\frac{2\pi n}{N}\right)
    $$

    DFT :

    $$
    X[k] = \sum_{n=0}^{N-1} w[n]\,x[n]\,e^{-2\pi i k n/N}
    $$

    Bin $k$ is the frequency $k f_s / N$, so the bins are 31.25 Hz apart. The second half
    ($k > N/2$) mirrors the first, because $x$ is real.
    """)


@app.cell
def _(N, frame, np):
    n = np.arange(N)
    window = 0.5 * (1 - np.cos(2 * np.pi * n / N))

    # Row k, column n
    dft_matrix = np.exp(-2j * np.pi * np.outer(n, n) / N)
    print(dft_matrix.dtype, dft_matrix.shape)
    spectrum = dft_matrix @ (window * frame)
    print(spectrum.dtype, spectrum.shape)
    return dft_matrix, spectrum


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 3. The cepstrum

    $$
    L[k] = \log|X[k]|
    \qquad
    c[q] = \frac1N \sum_{k=0}^{N-1} L[k]\,e^{2\pi i k q/N}
    $$

    $q$ is the quefrency. It is counted in samples, so $q / f_s$ is a time. The imaginary part is 0, because
    $L$ is real and symmetric.
    """)


@app.cell
def _(N, dft_matrix, np, spectrum):
    log_spectrum = np.log(np.abs(spectrum))
    cepstrum = (dft_matrix.conj() @ log_spectrum).real / N
    print(cepstrum.dtype, cepstrum.shape)
    return cepstrum, log_spectrum


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 4. Liftering

    Let $K$ be the set of quefrencies we keep. We set the others to 0 and go back to the frequency domain:

    $$
    \underbrace{L[k]}_{\log|X|}
    = \underbrace{\sum_{q \in K} c[q]\,e^{-2\pi i k q/N}}_{\text{kept} \;\approx\; \log|\mathcal F\{h\}|} + \underbrace{\sum_{q \notin K} c[q]\,e^{-2\pi i k q/N}}_{\text{rejected} \;\approx\; \log|\mathcal F\{e\}|}
    $$

    The cepstrum is symmetric too ($c[q] = c[N-q]$), so $q$ and $N - q$ are always kept or rejected together.
    That is why the slider stops at $N/2$, which is 16 ms.

    **Things to try**

    - Move the right handle across the peak near 6.6 ms. That is the period of the voice
      ($1 / 6.6\text{ ms} \approx 152$ Hz), and the harmonics jump from the rejected curve to the kept one.
    - Lower the right handle to 1 ms or less: the kept curve becomes too smooth and the formants merge.
    - Move the left handle just above 0: $c[0]$, the average level, is now rejected, so the kept curve
      drops or rises to be centered on 0.
    """)


@app.cell(hide_code=True)
def _(N, SAMPLE_RATE, mo):
    quefrency_slider = mo.ui.range_slider(
        steps=[q / SAMPLE_RATE * 1000 for q in range(N // 2 + 1)],
        value=[0, 3],
        label="Quefrencies to keep (ms)",
        show_value=True,
        full_width=True,
    )
    quefrency_slider
    return (quefrency_slider,)


@app.cell
def _(N, SAMPLE_RATE, cepstrum, dft_matrix, np, quefrency_slider):
    _first, _last = [round(ms * SAMPLE_RATE / 1000) for ms in quefrency_slider.value]
    _q = np.arange(N)
    _mirrored_q = np.minimum(_q, N - _q)
    is_kept = (_mirrored_q >= _first) & (_mirrored_q <= _last)

    log_h = (dft_matrix @ np.where(is_kept, cepstrum, 0)).real
    log_e = (dft_matrix @ np.where(is_kept, 0, cepstrum)).real
    return is_kept, log_e, log_h


@app.cell(hide_code=True)
def _(
    COLORS,
    N,
    SAMPLE_RATE,
    cepstrum,
    is_kept,
    log_e,
    log_h,
    log_spectrum,
    np,
    plt,
):
    _half = slice(0, N // 2 + 1)
    _ms = np.arange(N)[_half] / SAMPLE_RATE * 1000
    _khz = np.arange(N)[_half] * SAMPLE_RATE / N / 1000

    _fig, (_top, _middle, _bottom) = plt.subplots(3, 1, figsize=(10, 9), layout="constrained")

    for _mask, _name in [(is_kept[_half], "kept"), (~is_kept[_half], "rejected")]:
        _top.vlines(_ms[_mask], 0, cepstrum[_half][_mask], color=COLORS[_name], linewidth=1.5, label=_name)
    _limit = 1.1 * np.abs(cepstrum[1 : N // 2]).max()
    _top.set(
        title=f"Cepstrum (c[0] = {cepstrum[0]:.2f} may go off the chart)",
        xlabel="Quefrency (ms)",
        ylim=(-_limit, _limit),
    )
    _top.legend(loc="upper right")

    _middle.plot(_khz, log_spectrum[_half], color=COLORS["original"], linewidth=1, label="original: log|F{e * h}|")
    _middle.plot(_khz, log_h[_half], color=COLORS["kept"], linewidth=2, label="kept: log|F{h}|")
    _middle.set(title="Original and kept part", xlabel="Frequency (kHz)")
    _middle.legend(loc="upper right")

    _bottom.plot(_khz, log_e[_half], color=COLORS["rejected"], linewidth=1.5)
    _bottom.set(title="Rejected part: log|F{e}|", xlabel="Frequency (kHz)")

    # Fixed limits, so that the curves can be compared while the slider moves
    _y_range = (min(log_spectrum.min(), -3) - 0.5, max(log_spectrum.max(), 3) + 0.5)
    _middle.set_ylim(_y_range)
    _bottom.set_ylim(_y_range)
    _fig


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 5. From the cepstrum to the MFCCs

    MFCCs follow the same path with two changes: the frequencies are first grouped into **mel bands**, and the
    inverse Fourier transform is replaced by a **discrete cosine transform** (DCT).

    **The mel scale** (after the word melody) is a perceptual scale of pitches judged by listeners to be equal in distance from one another.

    **A mel band** is a single frequency channel from a mel-spaced filter bank. We can think of it as a weighted group (one for each mel range) of adjacent FFT **bins** merged together to match how humans perceive pitch—narrower at low frequencies for fine detail, and wider at high frequencies.
    """)


@app.cell
def _(N, SAMPLE_RATE, np, spectrum):
    BAND_COUNT = 40


    def hz_to_mel(f):
        return np.where(f < 1000, 3 * f / 200, 15 + 27 * np.log(np.maximum(f, 1000) / 1000) / np.log(6.4))


    def mel_to_hz(mel):
        return np.where(mel < 15, 200 * mel / 3, 1000 * 6.4 ** ((mel - 15) / 27))


    _edges = mel_to_hz(np.linspace(0, hz_to_mel(SAMPLE_RATE / 2), BAND_COUNT + 2))
    # One row per band
    _low, _center, _high = [_edges[i : i + BAND_COUNT, None] for i in range(3)]
    _f = np.arange(N // 2 + 1) * SAMPLE_RATE / N
    triangles = (
        2 / (_high - _low) * np.maximum(0, np.minimum((_f - _low) / (_center - _low), (_high - _f) / (_high - _center)))
    )

    band_levels = 10 * np.log10(triangles @ np.abs(spectrum[: N // 2 + 1]) ** 2)
    return BAND_COUNT, band_levels


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **A discrete cosine transform (DCT)** expresses a finite sequence of data points in terms of a sum of cosine functions oscillating at different frequencies. In our case, it writes the 40 levels (mel bands) as a sum of cosines, from the slowest to the fastest:

    $$
    C[j] = \alpha_j \sum_{m=1}^{M} S[m] \cos\left(\frac{\pi j (2m-1)}{2M}\right)
    \qquad
    \alpha_0 = \sqrt{\tfrac1M}, \quad \alpha_{j>0} = \sqrt{\tfrac2M}
    $$

    where $S[m]$ is the level of mel band $m$ (in decibels), and $M = 40$ is the number of bands.

    $\log|X|$ is symmetric, so the sines of its Fourier transform cancel out. That's why cosines are enough.

    The $C[j]$ are the **MFCCs**. We only keep the first 13 of them (liftering).

    The slow cosines describe $h$, and the fast ones that describe $e$ are thrown away.
    """)


@app.cell
def _(BAND_COUNT, band_levels, np):
    COEFFICIENT_COUNT = 13

    _j = np.arange(COEFFICIENT_COUNT)
    _m = np.arange(1, BAND_COUNT + 1)
    _scale = np.where(_j == 0, np.sqrt(1 / BAND_COUNT), np.sqrt(2 / BAND_COUNT))
    dct_matrix = _scale[:, None] * np.cos(np.pi * np.outer(_j, 2 * _m - 1) / (2 * BAND_COUNT))

    mfcc_by_hand = dct_matrix @ band_levels
    rebuilt_levels = dct_matrix.T @ mfcc_by_hand
    return COEFFICIENT_COUNT, mfcc_by_hand, rebuilt_levels


@app.cell(hide_code=True)
def _(
    BAND_COUNT,
    COEFFICIENT_COUNT,
    COLORS,
    band_levels,
    np,
    plt,
    rebuilt_levels,
):
    _bands = np.arange(1, BAND_COUNT + 1)
    _fig, _ax = plt.subplots(figsize=(10, 3.5), layout="constrained")
    _ax.plot(_bands, band_levels, color=COLORS["original"], marker="o", markersize=4, label="the 40 mel levels")
    _ax.plot(
        _bands, rebuilt_levels, color=COLORS["kept"], linewidth=2, label=f"rebuilt from {COEFFICIENT_COUNT} MFCCs"
    )
    _ax.set(xlabel="Mel band", ylabel="Level (dB)")
    _ax.legend()
    _fig


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## MFCCs with Librosa
    """)


@app.cell
def _(
    BAND_COUNT,
    COEFFICIENT_COUNT,
    N,
    SAMPLE_RATE,
    frame,
    librosa,
    mfcc_by_hand,
    pd,
):
    mfcc_librosa = librosa.feature.mfcc(
        y=frame, sr=SAMPLE_RATE, n_mfcc=COEFFICIENT_COUNT, n_mels=BAND_COUNT, n_fft=N, hop_length=N, center=False
    )[:, 0]

    pd.DataFrame(
        {"by hand": mfcc_by_hand, "librosa": mfcc_librosa, "difference": mfcc_by_hand - mfcc_librosa}
    ).rename_axis("coefficient")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Imports and settings
    """)


@app.cell
def _():
    import librosa
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    COLORS = {"original": "#8a8a86", "kept": "#2a78d6", "rejected": "#eb6834"}
    return COLORS, librosa, np, pd, plt


if __name__ == "__main__":
    app.run()
