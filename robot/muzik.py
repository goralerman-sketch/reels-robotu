"""Özgün piyano müziği üretir. Her gönderi numarası için farklı bir parça çıkar; telif sorunu yoktur."""
import numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100

def _hz(m): return 440 * 2 ** ((m - 69) / 12)

def _nota(m, sure, guc, r):
    f = _hz(m); n = int(sure * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for k in range(1, 13):
        fk = k * f * np.sqrt(1 + 0.00035 * k * k)
        if fk > 7000: break
        a = k ** -1.55 * np.exp(-0.22 * k * (1.25 - guc))
        T = 3.6 * (f / 220) ** -0.45 / (1 + 0.33 * k)
        for d in (-0.35, 0.35):
            y += a * np.exp(-t / T) * np.sin(2 * np.pi * fk * 2 ** (d / 1200) * t + r.uniform(0, 6.28))
    at = int(0.007 * SR); y[:at] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(at) / at)
    son = min(n, int(0.25 * SR)); y[-son:] *= np.linspace(1, 0, son)
    ck = int(0.03 * SR); c = r.normal(0, 1, ck) * np.exp(-np.arange(ck) / (0.006 * SR))
    y[:ck] += 0.05 * sosfilt(butter(2, 700, 'low', fs=SR, output='sos'), c)
    return y * guc * 0.5

def _ortam(sahne, n, r):
    g = lambda: r.normal(0, 1, n); t = np.arange(n) / SR
    f = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
    if sahne == 'cam':
        y = np.stack([f(g(), 500, 6500), f(g(), 500, 6500)]) * 0.030
        for _ in range(int(n / SR * 9)):
            i = r.integers(0, n - 3000); fr = r.uniform(900, 2600); m = 2400; e = np.arange(m) / SR
            y[r.integers(0, 2), i:i + m] += r.uniform(.01, .035) * np.sin(2 * np.pi * fr * e * (1 + 3 * e)) * np.exp(-e * 160)
        return y
    if sahne == 'deniz':
        z = 0.5 + 0.5 * np.sin(2 * np.pi * t / 7.5 - 1.2); z2 = 0.5 + 0.5 * np.sin(2 * np.pi * t / 7.5 - 0.7)
        return np.stack([f(g(), 150, 1500) * (0.018 + 0.06 * z ** 3), f(g(), 150, 1500) * (0.018 + 0.06 * z2 ** 3)])
    if sahne == 'bank':
        z = 0.6 + 0.4 * np.sin(2 * np.pi * t / 9)
        return np.stack([f(g(), 180, 620) * 0.035 * z, f(g(), 180, 620) * 0.035 * z])
    y = np.stack([f(g(), 90, 500), f(g(), 90, 500)]) * 0.012
    if sahne == 'istasyon':  # uzaktan geçen tren: uğultu ve ray tıkırtısı (video.Istasyon ile aynı süre)
        a, b = 2.2, 2.2 + (3240 + 1080) / 520; z = np.clip((t - a + .8) / 2.4, 0, 1) * np.clip((b + 1.2 - t) / 2.6, 0, 1); z = z * z * (3 - 2 * z); sag = np.clip((t - a) / (b - a), 0, 1)
        u = f(g(), 60, 420) * z * .10; y += np.stack([u * np.sqrt(.25 + .5 * sag), u * np.sqrt(.75 - .5 * sag)]); s = a
        while s < min(b, n / SR - .4):
            for ek in (0, .17):
                i = int((s + ek) * SR); m = 3200; e = np.arange(m) / SR
                v = (np.sin(2 * np.pi * 170 * e) + .5 * r.normal(0, 1, m) * np.exp(-e * 220)) * np.exp(-e * 70) * .05 * z[i]
                y[:, i:i + m] += v
            s += .775
        return y
    if sahne == 'masa':  # duvar saati
        for j, s in enumerate(np.arange(0.4, n / SR - 0.1, 1.0)):
            i = int(s * SR); m = 1300; e = np.arange(m) / SR
            tk = np.sin(2 * np.pi * (2100 if j % 2 else 1700) * e) * np.exp(-e * 330) * 0.035
            y[0, i:i + m] += tk; y[1, i:i + m] += tk * .6
    return y

DIZI = [  # minör tonda akor yürüyüşleri (köke uzaklık, minör mü)
    [(0, 1), (8, 0), (3, 0), (10, 0)], [(0, 1), (5, 1), (8, 0), (10, 0)],
    [(8, 0), (10, 0), (0, 1), (3, 0)], [(0, 1), (3, 0), (8, 0), (5, 1)], [(5, 1), (0, 1), (8, 0), (10, 0)]]

def uret(yol, sure, sahne, no):
    r = np.random.default_rng(1000 + no)
    n = int(sure * SR); kuru = np.zeros((2, n + SR * 8))
    kok = 57 + int(r.choice([0, -2, 2, -5, 3])); yur = DIZI[int(r.integers(len(DIZI)))]
    vurus = 60 / r.uniform(62, 70)
    def koy(m, s, d, g, p):
        i = int(max(0, s + r.normal(0, .010)) * SR); y = _nota(m, d, g, r); j = min(kuru.shape[1], i + len(y))
        kuru[0, i:j] += y[:j - i] * np.sqrt(1 - p); kuru[1, i:j] += y[:j - i] * np.sqrt(p)
    gam = [0, 2, 3, 5, 7, 8, 10]; motif = [int(x) for x in r.choice([0, 1, 2, 4], 4)]; ritim = [[0, 1.5, 3], [0, 1, 2.5], [0.5, 2, 3], [0, 2, 3.5]][int(r.integers(4))]
    s = 0.0; b = 0
    while s < sure - 0.5:
        k, mn = yur[b % 4]; kk = kok + k; kk -= 12 if k > 6 else 0
        uc = kk + (3 if mn else 4)
        for i, m in enumerate([kk - 12, kk - 5, kk, uc, kk + 7, uc, kk, kk - 5]):
            koy(m, s + i * vurus / 2, 3.4 if i == 0 else 2.3, (0.52 if i == 0 else 0.30) * r.uniform(.88, 1.1), 0.36)
        if b > 0 or sure < 10:
            akor = [kk + 12, uc + 12, kk + 19, uc + 24]
            for i, rt in enumerate(ritim):
                m = akor[(motif[(i + b // 2) % 4] + (1 if i == 2 else 0)) % 4]
                if m > kok + 26: m -= 12
                koy(m, s + rt * vurus, 3.6, (0.58 if i == 0 else 0.46) * r.uniform(.9, 1.08), 0.62)
                if i == 1 and r.random() < .45:  # geçiş notası
                    koy(min((kok + 12 + g for g in gam), key=lambda q: abs(q - m - 2)), s + (rt + .5) * vurus, 2.0, .3, .62)
        s += 4 * vurus; b += 1
    # yumuşak yaylı zemin
    t = np.arange(kuru.shape[1]) / SR; bar = 4 * vurus
    for b2 in range(int(sure / bar) + 1):
        k, mn = yur[b2 % 4]; kk = kok + k - (12 if k > 6 else 0)
        z = np.clip((t - b2 * bar) / 1.6, 0, 1) * np.clip((b2 * bar + bar + 1.4 - t) / 1.6, 0, 1); w = z > 0
        for m, p in ((kk, .4), (kk + 7, .6), (kk + (15 if mn else 16), .5)):
            for h, a in ((1, 1), (2, .3), (3, .1)):
                y = a * .017 * np.sin(2 * np.pi * _hz(m) * h * t[w] + 3 * np.sin(2 * np.pi * .19 * t[w]) * .05 * h) * z[w]
                kuru[0, w] += y * (1 - p) * 2; kuru[1, w] += y * p * 2
    kuru = sosfilt(butter(1, 2600, 'low', fs=SR, output='sos'), kuru, axis=1)
    L = int(3.0 * SR); e = np.exp(-np.arange(L) / (0.75 * SR))
    ir = np.stack([sosfilt(butter(1, [180, 3200], 'band', fs=SR, output='sos'), r.normal(0, 1, L) * e) for _ in range(2)])
    ir[:, :int(.018 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    y = kuru * 0.8 + np.stack([fftconvolve(kuru[i], ir[i])[:kuru.shape[1]] for i in range(2)]) * 0.42
    y = y[:, :n]; y /= np.abs(y).max() + 1e-9
    y = y * 0.80 + _ortam(sahne, n, r)
    z = np.ones(n); a = int(.05 * SR); z[:a] = np.linspace(0, 1, a); a = int(1.4 * SR); z[-a:] = np.cos(np.linspace(0, np.pi / 2, a)) ** 2
    y = np.tanh(y * z * 1.15) * .84
    with wave.open(yol, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y.T * 32767).astype('<i2').tobytes())
