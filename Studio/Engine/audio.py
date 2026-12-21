import subprocess as sp
import numpy as np
from scipy import signal, ndimage
from imageio_ffmpeg import get_ffmpeg_exe

FF = get_ffmpeg_exe()


def analyze(src, start, duration):
    cmd = [
        FF,
        "-v",
        "error",
        "-nostdin",
        "-ss",
        str(start),
        "-i",
        str(src),
        "-t",
        str(duration),
        "-map",
        "0:a:0",
        "-ar",
        "12000",
        "-ac",
        "1",
        "-f",
        "f32le",
        "-",
    ]
    audio = np.frombuffer(sp.check_output(cmd), "<f4")
    if len(audio) < 12000:
        raise ValueError("Select at least one second with audio")
    frames = len(audio) // 200
    win = np.lib.stride_tricks.sliding_window_view(np.pad(audio, (512, 512)), 1024)[
        ::100
    ][: frames * 2]
    mag = np.abs(np.fft.rfft(win * np.hanning(1024), axis=1))
    flux = np.maximum(0, np.diff(np.log1p(mag), axis=0, prepend=mag[:1])).sum(axis=1)
    bass = np.linalg.norm(mag[:, 2:12], axis=1)

    def norm(x):
        return np.clip(x / (np.percentile(x, 98) + 1e-8), 0, 1)

    hits = norm(flux) + 0.45 * norm(np.maximum(0, np.diff(bass, prepend=0)))
    env = ndimage.gaussian_filter1d(hits, 1.6)
    env -= ndimage.uniform_filter1d(env, 43)
    ac = signal.correlate(env, env, mode="full", method="fft")[len(env) - 1 :]
    lags = np.arange(40, min(len(ac), 102))
    combined = ac[lags].copy()
    for multiple, weight in [(2, 0.82), (3, 0.47), (4, 0.82), (8, 0.32)]:
        good = lags * multiple < len(ac)
        combined[good] += weight * ac[lags[good] * multiple]
    score = combined * (1 - 0.19 * (np.log2(lags / 60) ** 2))
    lag = int(lags[np.argmax(score)]) if score.max() > 0 else 60
    # Refine period and offset against the whole excerpt, then snap locally.
    best = (-np.inf, 0, lag)
    for step in np.arange(lag - 1, lag + 1.01, 0.05):
        for off in range(lag):
            ix = np.arange(off, len(env), step).astype(int)
            # Floating-point arange can include the exclusive endpoint.
            ix = ix[ix < len(env)]
            if not ix.size:
                continue
            val = env[ix].mean()
            if val > best[0]:
                best = val, off, step
    _, off, step = best
    beats = []
    for i in np.arange(off, len(env), step):
        a, b = max(0, int(i) - 5), min(len(env), int(i) + 6)
        k = a + int(np.argmax(env[a:b]))
        beats.append(round(k / 120, 4))
    return (
        frames,
        round(7200 / step, 2),
        beats,
        norm(ndimage.gaussian_filter1d(bass, 4)),
    )
