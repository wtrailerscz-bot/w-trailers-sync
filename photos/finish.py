"""Dokončení fotky pro e-shop: ořez produktu, mírná variace, čtvercové bílé plátno, neutrální stín,
logo W trailers (12 % krytí), JPEG kvalita 100.

Variace je deterministická podle seedu (kód produktu + pořadí fotky), takže opakovaný běh dá stejný výsledek.
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = Image.open(os.path.join(HERE, 'logo.png')).convert('RGBA')
SIZE = 1500          # výsledný čtverec
MARGIN = 0.09        # okraj kolem produktu
LOGO_OPACITY = 0.12


def background_mask(rgb):
    """Pozadí = světlé nebarevné pixely spojené s okrajem fotky (+ velké téměř bílé plochy)."""
    a = np.asarray(rgb.convert('RGB')).astype(np.int16)
    g = a.mean(2)
    sat = a.max(2) - a.min(2)
    h0, w0 = g.shape
    bw = max(3, min(h0, w0) // 50)
    border_px = np.concatenate([g[:bw].ravel(), g[-bw:].ravel(), g[:, :bw].ravel(), g[:, -bw:].ravel()])
    level = float(np.percentile(border_px, 60))          # jas podkladu
    thr = min(max(level - 9, 215), 246)
    light = ((g > thr) & (sat < 12)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(light, connectivity=4)
    h, w = light.shape
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    big = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 0.02 * h * w and i not in border]
    for i in big:
        if (g[lab == i] > 245).mean() > 0.9:
            bg |= lab == i
    return bg


def whiten_bg(rgb):
    bg = background_mask(rgb)
    soft = cv2.GaussianBlur(bg.astype(np.float32), (5, 5), 0)
    a = np.asarray(rgb.convert('RGB')).astype(np.float32)
    a = a * (1 - soft[..., None]) + 255 * soft[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), ~bg


def bbox(rgb):
    img, prod = whiten_bg(rgb)
    mask = cv2.morphologyEx(prod.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(mask)
    if len(xs) < 50:
        return img, (0, 0, rgb.width, rgb.height), mask
    return img, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), mask


def is_drawing(img_bgr):
    """Technický výkres/schéma: skoro jen bílá a tmavé čáry, bez barev a polotónů."""
    a = img_bgr.astype(np.int16)
    g = a.mean(2)
    sat = a.max(2) - a.min(2)
    nonwhite = g < 235
    if nonwhite.mean() < 0.005:
        return False
    mid = ((g > 90) & (g < 215))[nonwhite].mean()
    return bool((sat > 25).mean() < 0.002 and mid < 0.35)


def finish(img_bgr, seed, drawing=None):
    if drawing is None:
        drawing = is_drawing(img_bgr)
    rng = np.random.default_rng(seed)
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    if not drawing:
        a = np.asarray(im).astype(np.float32) / 255.0
        a = a ** rng.uniform(0.92, 1.08)                                 # gamma
        a = (a - 0.5) * rng.uniform(1.03, 1.08) + 0.5                     # kontrast
        t = rng.choice([-1, 1]) * rng.uniform(0.025, 0.045)              # barevná teplota
        a[..., 0] *= 1 + t
        a[..., 2] *= 1 - t
        im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    im, (x0, y0, x1, y1), mask = bbox(im)
    if not drawing:
        # směrové světlo jen na produktu (gradient pod náhodným úhlem)
        h, w = mask.shape
        ang = rng.uniform(0, 2 * np.pi)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        grad = ((xx / w - 0.5) * np.cos(ang) + (yy / h - 0.5) * np.sin(ang)) * 2
        amp = rng.uniform(0.10, 0.16) / 2
        a = np.asarray(im).astype(np.float32)
        m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3)[..., None]
        a = a * (1 + amp * grad[..., None] * m)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    prod = im.crop((x0, y0, x1, y1))
    pmask = Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    # mírné pootočení (jen fotky, ne výkresy)
    angle = 0 if drawing else rng.choice([-1, 1]) * rng.uniform(2.5, 4.5)
    if angle:
        prod = prod.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255))
        pmask = pmask.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=0)
    inner = int(SIZE * (1 - 2 * MARGIN))
    sc = min(inner / prod.width, inner / prod.height)
    nw, nh = max(1, int(prod.width * sc)), max(1, int(prod.height * sc))
    prod = prod.resize((nw, nh), Image.LANCZOS)
    if sc > 1.2:
        prod = prod.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    pmask = pmask.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new('RGB', (SIZE, SIZE), (255, 255, 255))
    ox, oy = (SIZE - nw) // 2, (SIZE - nh) // 2
    if not drawing:
        # neutrální šedý stín pod produktem
        sh = Image.new('L', (SIZE, SIZE), 0)
        sh.paste(pmask.point(lambda v: int(v * 0.22)), (ox + int(SIZE * 0.006), oy + int(SIZE * 0.012)))
        sh = sh.filter(ImageFilter.GaussianBlur(SIZE * 0.012))
        canvas = Image.composite(Image.new('RGB', (SIZE, SIZE), (120, 120, 120)), canvas, sh)
    # produkt přes stín: bílé pixely produktu nesmí stín zakrýt
    pa = np.asarray(prod).astype(np.float32)
    ca = np.asarray(canvas).astype(np.float32)
    region = ca[oy:oy + nh, ox:ox + nw]
    region[:] = np.minimum(region, pa) if not drawing else pa
    canvas = Image.fromarray(np.clip(ca, 0, 255).astype(np.uint8))
    # logo
    lw = int(SIZE * 0.55)
    logo = LOGO.resize((lw, int(LOGO.height * lw / LOGO.width)), Image.LANCZOS)
    alpha = logo.split()[3].point(lambda v: int(v * LOGO_OPACITY))
    lx, ly = (SIZE - logo.width) // 2, (SIZE - logo.height) // 2
    under = np.asarray(canvas.crop((lx, ly, lx + logo.width, ly + logo.height)).convert('L')).astype(np.float32)
    la = np.asarray(alpha).astype(np.float32) > 0
    if la.any() and under[la].mean() < 110:          # tmavý produkt pod logem → světlé logo
        logo = Image.merge('RGBA', [Image.new('L', logo.size, 255)] * 3 + [alpha])
    else:
        logo.putalpha(alpha)
    canvas = canvas.convert('RGBA')
    canvas.alpha_composite(logo, ((SIZE - logo.width) // 2, (SIZE - logo.height) // 2))
    return canvas.convert('RGB')


def save_jpg(im, path):
    im.save(path, 'JPEG', quality=100, subsampling=0)
