"""Odstranění vodoznaku VAPP (velký nápis „VAPP ®“ uprostřed fotky).

Vodoznak tmaví fotku násobením: pozorováno = originál · (1 − (1−K)·maska), K ≈ 235/255.
Maska (wm_template.npy) je odvozená z 26 fotek 1300×975; pro jiné rozměry se najde
měřítko a posun tak, aby po odečtení zmizely hrany nápisu.
"""
import os
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
K = 235.0 / 255.0
T0 = np.load(os.path.join(HERE, 'wm_template.npy')).astype(np.float32)   # 975×1300
TH, TW = T0.shape


def place(shape, s, dx, dy):
    """Maska vodoznaku pro obrázek daného tvaru: měřítko s, střed posunutý o (dx, dy)."""
    h, w = shape[:2]
    M = np.float32([[s, 0, w / 2 + dx - s * TW / 2], [0, s, h / 2 + dy - s * TH / 2]])
    return cv2.warpAffine(T0, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)


def deblend(img, m):
    f = 1.0 - (1.0 - K) * m
    return np.clip(img.astype(np.float32) / f[..., None], 0, 255)


def _grad_log(x, clip=0.4):
    """Gradient logaritmu jasu; ořezaný, aby ostré hrany produktu nepřehlušily slabé hrany vodoznaku."""
    L = np.log(np.maximum(x, 40.0))
    gx = cv2.Sobel(L, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(L, cv2.CV_32F, 0, 1, ksize=3)
    return np.clip(gx, -clip, clip), np.clip(gy, -clip, clip)


def _score(g, m):
    """Zbytková energie hran na okraji masky (menší = lepší); slouží jako kontrola kvality."""
    o = g / (1.0 - (1.0 - K) * m)
    edge = cv2.morphologyEx((m > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    if edge.sum() < 50:
        return 0.0
    gx, gy = _grad_log(o)
    mx, my = _grad_log(255 * (1.0 - (1.0 - K) * m))
    n = np.hypot(mx, my)[edge] + 1e-6
    # průmět gradientu výsledku na směr hrany vodoznaku – zbylý nápis dá kladnou hodnotu
    return float(np.mean((gx[edge] * mx[edge] + gy[edge] * my[edge]) / n) * 1000)


def _corr(g, s, q):
    """Korelace gradientů log(obrázku) s gradienty log(vodoznaku) pro všechny posuny (FFT)."""
    h, w = g.shape
    m = place((h, w), s / q, 0, 0)
    gx, gy = _grad_log(g)
    mx, my = _grad_log(255 * (1.0 - (1.0 - K) * m))
    F = lambda a: np.fft.rfft2(a)
    c = np.fft.irfft2(F(gx) * np.conj(F(mx)) + F(gy) * np.conj(F(my)), s=(h, w))
    return c / (np.sqrt((mx ** 2 + my ** 2).sum()) + 1e-6)


def fit(img, max_shift=120):
    """Najde měřítko a posun vodoznaku. Vrací (s, dx, dy, síla_shody)."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h, w = g.shape
    q = 3
    gs = cv2.resize(g, (w // q, h // q), interpolation=cv2.INTER_AREA)
    hs, ws = gs.shape
    r = max_shift // q
    best = None
    base = min(w / TW, h / TH)
    for s in np.arange(base * 0.8, max(w / TW, h / TH) * 1.15, base * 0.01):
        c = _corr(gs, s, 1.0 * q)
        c = np.roll(np.roll(c, r, 0), r, 1)[:2 * r + 1, :2 * r + 1]
        iy, ix = np.unravel_index(np.argmax(c), c.shape)
        val = c[iy, ix]
        if best is None or val > best[0]:
            best = (val, s, (ix - r) * q, (iy - r) * q)
    _, s0, dx0, dy0 = best
    # zpřesnění v plném rozlišení
    best = None
    for s in np.arange(s0 * 0.99, s0 * 1.0101, s0 * 0.0025):
        c = _corr(g, s, 1.0)
        rr = 8
        c = np.roll(np.roll(c, -dy0 + rr, 0), -dx0 + rr, 1)[:2 * rr + 1, :2 * rr + 1]
        iy, ix = np.unravel_index(np.argmax(c), c.shape)
        if best is None or c[iy, ix] > best[0]:
            best = (c[iy, ix], s, dx0 + ix - rr, dy0 + iy - rr)
    val, s, dx, dy = best
    return s, int(dx), int(dy), float(val)


def whiten(o):
    """Téměř bílé, nebarevné pixely pozadí srovná na čistě bílou (plynule)."""
    hsv = cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
    gray = o.mean(axis=2)
    w = np.clip((gray - 238) / 8.0, 0, 1) * (hsv[..., 1] < 12)
    return o * (1 - w[..., None]) + 255 * w[..., None]


def residual(o, m):
    """Kolik vodoznaku zůstalo vidět (kontrast hran nápisu ve výsledku). Nad ~6 = podezřelé."""
    g = cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    return _score(g, m)


def clean(path_in, path_out=None):
    img = cv2.imread(path_in, cv2.IMREAD_COLOR)
    s, dx, dy, sc = fit(img)
    m = place(img.shape, s, dx, dy)
    o = deblend(img, m)
    # okraje nápisu: jemné doladění mediánem jen v tenkém pásu hrany
    edge = cv2.morphologyEx((m > 0.05).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)) > 0
    med = cv2.medianBlur(np.clip(o, 0, 255).astype(np.uint8), 3).astype(np.float32)
    o[edge] = med[edge]
    o = whiten(o)
    res = residual(o, m)
    out = np.clip(o + 0.5, 0, 255).astype(np.uint8)
    if path_out:
        cv2.imwrite(path_out, out)
    return out, dict(scale=round(float(s), 4), dx=int(dx), dy=int(dy), fit=round(sc, 2), residual=round(res, 2))


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        _, info = clean(p, os.path.splitext(p)[0] + '_clean.png')
        print(p, info)
