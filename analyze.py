import subprocess, numpy as np
from scipy.signal import find_peaks

x = np.frombuffer(
    subprocess.check_output(
        "ffmpeg -loglevel error -i song.mp3 -ar 12000 -ac 1 -f f32le -".split()
    ),
    np.float32,
)
s = np.abs(
    np.fft.rfft(
        np.lib.stride_tricks.sliding_window_view(x, 600)[::120] * np.hanning(600)
    )
)
flux = np.maximum(0, np.diff(np.log1p(s), axis=0)).sum(1)
p = find_peaks(flux, distance=18, prominence=12)[0]
np.savetxt("hits.txt", np.c_[p / 100 + 0.03, flux[p]], fmt="%.3f")
for j in range(0, 200, 20):
    a = flux[j * 100 : j * 100 + 2000]
    b = np.correlate(a - a.mean(), a - a.mean(), "full")[len(a) - 1 :]
    print(
        j,
        sorted(find_peaks(b[:165])[0], key=lambda i: -b[i])[:5],
        sorted(p[(p > j * 100) & (p < j * 100 + 2000)], key=lambda i: -flux[i])[:5],
    )
