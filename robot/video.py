"""Bir metni 1080x1920 animasyonlu, müzikli Reels videosuna çevirir."""
import json, math, os, shutil, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import muzik
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
YAZI = os.path.join(KOK, 'varliklar', 'yazi'); SAHNE = os.path.join(KOK, 'varliklar', 'sahne')
BILGI = json.load(open(os.path.join(SAHNE, 'bilgi.json'), encoding='utf-8'))
yum = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x)))

def ffmpeg():
    if shutil.which('ffmpeg'): return 'ffmpeg'
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()

def oku(ad):
    a = np.asarray(Image.open(os.path.join(SAHNE, ad + '.png')).convert('RGBA'))
    return a
def ustune(kare, rgb, al, x=0, y=0):
    """rgb: uint8/float HxWx3, al: 0..1 HxW"""
    h, w = al.shape; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    a = al[y0 - y:y1 - y, x0 - x:x1 - x, None]; r = kare[y0:y1, x0:x1].astype(np.float32)
    c = rgb if np.ndim(rgb) == 1 else rgb[y0 - y:y1 - y, x0 - x:x1 - x]
    kare[y0:y1, x0:x1] = np.clip(r + (np.asarray(c, np.float32) - r) * a, 0, 255).astype(np.uint8)
def isik_ekle(kare, rgb, al, x, y):
    h, w = al.shape; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    r = kare[y0:y1, x0:x1].astype(np.float32); e = al[y0 - y:y1 - y, x0 - x:x1 - x, None] * np.asarray(rgb, np.float32)
    kare[y0:y1, x0:x1] = (255 - (255 - r) * (1 - e / 255)).clip(0, 255).astype(np.uint8)
def gurultu(w, h, olcek, r):
    k = r.random((h // olcek + 3, w // olcek + 3)).astype(np.float32); k[-1] = k[0]
    return cv2.resize(k, (w, h), interpolation=cv2.INTER_CUBIC)
def parilti(R):
    y, x = np.mgrid[-R:R + 1, -R:R + 1] / R
    return (np.clip(1 - np.sqrt(x * x + y * y), 0, 1) ** 2).astype(np.float32)

# ------------------------------------------------------------------ sahneler
class Pencereler:
    odak = (511, 1273); yakin = 0.13
    def __init__(s, r, sure, kapanis):
        s.arka = oku('pencereler_arka')[..., :3]; i = oku('pencereler_isik'); s.irgb = i[..., :3]; s.ia = i[..., 3].astype(np.float32) / 255
        s.p = BILGI['pencereler']; d = [k for k, p in enumerate(s.p) if not p['ana']]; r.shuffle(d)
        s.kapan = {k: 1.6 + (kapanis - 2.4) * j / max(1, len(d) - 1) for j, k in enumerate(d)}; s.kap = kapanis
        s.yil = [(int(r.integers(40, 1040)), int(r.integers(30, 860)), r.uniform(.5, 1.6), r.uniform(0, 6)) for _ in range(26)]; s.pr = parilti(7); s.hale = parilti(190)
        c = np.zeros((266, 258), np.float32); c[80:186, 80:178] = 1; s.cev = cv2.GaussianBlur(c, (0, 0), 24)
    def ciz(s, t):
        k = s.arka.copy()
        for x, y, h, f in s.yil: isik_ekle(k, (225, 235, 245), s.pr * (.35 + .35 * math.sin(t * h * 2 + f)), x, y)
        for i, p in enumerate(s.p):
            g = 1.0 if p['ana'] else 1 - yum((t - s.kapan[i]) / .22)
            if g <= 0: continue
            x, y = p['x'], p['y']; y1 = min(H, y + 106)
            isik_ekle(k, (120, 160, 175) if p['soguk'] else (240, 175, 95), s.cev * g * (.75 if p['ana'] else .5), x - 80, y - 80)
            ustune(k, s.irgb[y:y1, x:x + 98], s.ia[y:y1, x:x + 98] * g, x, y)
        g = .16 + .22 * yum((t - s.kap + 1) / 2) + .015 * math.sin(t * 1.7)
        isik_ekle(k, (255, 205, 130), s.hale * g, 511 - 190, 1273 - 190)
        return k

def buhar_yap(r):
    return gurultu(220, 1024, 64, r), gurultu(220, 1024, 28, r)
class Masa:
    odak = (560, 1450); yakin = 0.07
    def __init__(s, r, sure, kapanis):
        s.arka = oku('masa_arka')[..., :3]; s.n1, s.n2 = buhar_yap(r)
        y, x = np.mgrid[0:430, 0:220].astype(np.float32); s.X, s.Y = x, y
        s.g = parilti(900)[::1, ::1]
    def ciz(s, t):
        k = s.arka.copy()
        u = 1 - s.Y / 430
        sal = 110 + (24 * np.sin(u * 5.2 - t * 1.25) + 12 * np.sin(u * 9 - t * 2.1)) * u
        gen = 16 + 44 * u
        m = np.exp(-((s.X - sal) / gen) ** 2) * np.clip(u * 7, 0, 1) * np.clip((1 - u) * 1.5, 0, 1)
        o = int(t * 62) % 1024; o2 = int(t * 95) % 1024; ix = np.arange(430)
        n = s.n1[(ix + o) % 1024] * .6 + s.n2[(ix + o2) % 1024] * .4
        isik_ekle(k, (255, 240, 220), (m * np.clip(n * 1.9 - .45, 0, 1) * .62).astype(np.float32), 330 - 110, 1432 - 425)
        f = 1 + .012 * math.sin(t * 2.3) + .008 * math.sin(t * 5.1 + 1)
        return cv2.convertScaleAbs(k, alpha=f)

class Cam:
    odak = (420, 1400); yakin = 0.06
    def __init__(s, r, sure, kapanis):
        s.arka = oku('cam_arka')[..., :3]; o = oku('cam_on'); s.on = o[..., :3]; s.oa = o[..., 3].astype(np.float32) / 255
        q = oku('cam_kuyruk'); s.kq = q; s.r = r
        b = cv2.GaussianBlur(s.arka, (0, 0), 3); s.ters = cv2.flip(b, 0)
        s.dur = [(int(r.integers(60, 1020)), int(r.integers(50, 1510)), float(r.uniform(2, 6.5))) for _ in range(430)]
        s.sabit = np.zeros((H, W), np.float32); s.isl = np.zeros((H, W), np.float32)
        for x, y, R in s.dur:
            cv2.ellipse(s.sabit, (x, y), (int(R), int(R * 1.25)), 0, 0, 360, .62, -1, cv2.LINE_AA)
            cv2.circle(s.isl, (int(x - R * .3), int(y - R * .4)), max(1, int(R * .32)), .75, -1, cv2.LINE_AA)
        s.kay = [dict(x=float(r.uniform(80, 1000)), t0=float(r.uniform(-9, sure)), h=float(r.uniform(150, 330)), R=float(r.uniform(6, 10)), f=float(r.uniform(0, 6)), y0=float(r.uniform(40, 700))) for _ in range(34)]
        s.yag = [(float(r.uniform(0, W)), float(r.uniform(0, 1600)), float(r.uniform(1500, 2300)), int(r.integers(26, 64))) for _ in range(95)]
    def ciz(s, t):
        k = s.arka.copy(); m = np.zeros((H, W), np.float32)
        for x, y, h, l in s.yag:
            yy = (y + h * t) % 1650 - 60; cv2.line(m, (int(x - yy * .05), int(yy)), (int(x - (yy + l) * .05), int(yy + l)), .16, 2, cv2.LINE_AA)
        ustune(k, np.array([190, 215, 220]), m)
        m = s.sabit.copy(); p = s.isl.copy()
        for d in s.kay:
            u = t - d['t0']
            if u < 0: continue
            hiz = lambda q: d['y0'] + d['h'] * (q + .28 * math.sin(q * 3.1 + d['f'])) * .55
            y = hiz(u); 
            if y > 1900: continue
            pts = np.array([[d['x'] + 7 * math.sin(yy * .017 + d['f']), yy] for yy in np.arange(max(d['y0'], y - 420), y + 1, 14)], np.int32)
            if len(pts) > 1: cv2.polylines(m, [pts], False, .34, int(d['R'] * .9), cv2.LINE_AA)
            c = (int(d['x'] + 7 * math.sin(y * .017 + d['f'])), int(y))
            cv2.ellipse(m, c, (int(d['R']), int(d['R'] * 1.45)), 0, 0, 360, .85, -1, cv2.LINE_AA); cv2.circle(p, (c[0] - 2, c[1] - 4), 2, 1., -1, cv2.LINE_AA)
        ustune(k, cv2.convertScaleAbs(s.ters, alpha=1.35, beta=26), m * .62); ustune(k, np.array([235, 245, 245]), p * .75)
        a = 5 * math.sin(t * 1.5) + 3 * math.sin(t * 3.7) * (math.sin(t * .6) > .2)
        M = cv2.getRotationMatrix2D((420, 1604), a, 1); q = cv2.warpAffine(s.kq, M, (W, H), flags=cv2.INTER_LINEAR)
        ustune(k, s.on, s.oa)
        ustune(k, q[1450:1720, 380:680, :3], q[1450:1720, 380:680, 3].astype(np.float32) / 255, 380, 1450)
        return k

class Bank:
    odak = (560, 1330); yakin = 0.07
    def __init__(s, r, sure, kapanis):
        s.arka = oku('bank_arka')[..., :3]; s.hale = parilti(420)
        s.kar = [(float(r.uniform(-60, W + 60)), float(r.uniform(0, H)), float(z), float(r.uniform(0, 6.3))) for z in np.r_[r.uniform(.3, .6, 170), r.uniform(.6, 1., 90), r.uniform(1.3, 2., 14)]]
        s.top = {R: cv2.GaussianBlur(cv2.circle(np.zeros((R * 6 + 1, R * 6 + 1), np.float32), (R * 3, R * 3), R, 1., -1, cv2.LINE_AA), (0, 0), R * .55) for R in range(1, 14)}
    def ciz(s, t):
        k = s.arka.copy()
        isik_ekle(k, (255, 205, 130), s.hale * (.20 + .02 * math.sin(t * 2.1) + .012 * math.sin(t * 7.3)), 806 - 420, 890 - 420)
        for x, y, z, f in s.kar:
            yy = (y + t * 105 * z) % (H + 60) - 30; xx = (x + 26 * z * math.sin(t * .8 + f) - t * 16 * z) % (W + 120) - 60
            R = max(1, min(13, int(round(z * 5.2)))); b = s.top[R]; q = 3 * R
            d = math.hypot(xx - 806, yy - 890); g = min(1., (.42 if z < .6 else .72 if z < 1.2 else .30) + .45 * max(0, 1 - d / 420))
            isik_ekle(k, (255, 244, 226) if d < 420 else (220, 232, 245), b * g, int(xx) - q, int(yy) - q)
        return k

class Deniz:
    odak = (560, 1250); yakin = 0.06
    def __init__(s, r, sure, kapanis):
        s.arka = oku('deniz_arka')[..., :3]; s.kay = oku('deniz_kayik'); s.u = kapanis
        s.h = 740; hh = s.h // 2; s.Y, s.X = np.mgrid[0:hh, 0:W // 2].astype(np.float32); s.d = s.Y / hh
        s.n = [gurultu(1024, 1024, o, r) for o in (16, 16)]; s.pr = parilti(150); s.yp = parilti(7)
        s.yil = [(int(r.integers(30, 1050)), int(r.integers(30, 800)), r.uniform(.5, 1.6), r.uniform(0, 6)) for _ in range(30)]
    def ciz(s, t):
        k = s.arka.copy()
        for x, y, h, f in s.yil: isik_ekle(k, (235, 242, 240), s.yp * (.35 + .35 * math.sin(t * h * 2 + f)), x, y)
        per = 1 / (.10 + s.d * 1.15)
        def ornek(n, hx, hy, ex, ey):
            mx = ((s.X - W / 4) * per * ex + 512 + hx * t) % 1023; my = (260 * per * ey + hy * t) % 1023
            return cv2.remap(n, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        a = ornek(s.n[0], 9, 26, .35, 1.5) * .5 + ornek(s.n[1], -13, 17, .5, 2.3) * .5
        gen = (16 + 125 * s.d) ; ay = np.exp(-((s.X - 345) / gen) ** 2)
        pir = np.clip((a - .52) * 7, 0, 1) * ay * (1 - .45 * s.d) + ay * .16
        dal = np.clip((a - .5) * 2.2, 0, 1) * .16 * (1 - .3 * s.d)
        isik_ekle(k, (250, 234, 196), cv2.resize(pir.astype(np.float32) * .85, (W, s.h)), 0, 1180)
        isik_ekle(k, (150, 190, 190), cv2.resize(dal.astype(np.float32), (W, s.h)), 0, 1180)
        bx = 385 + 9 * math.sin(t * .45); by = 1455 + 7 * math.sin(t * 1.35); ac = 2.6 * math.sin(t * 1.1 + .6)
        # yansıma + kayık
        yz = cv2.flip(s.kay, 0); M = cv2.getRotationMatrix2D((540, 960), -ac, .92); M[0, 2] += bx - 540; M[1, 2] += by + 104 - 960
        q = cv2.warpAffine(yz, M, (W, H))[1400:1800]; ys = np.arange(400, dtype=np.float32)
        mx = np.tile(np.arange(W, dtype=np.float32), (400, 1)) + (9 * np.sin(ys * .16 + t * 3) * np.clip((ys - 60) / 120, .2, 1.4))[:, None]
        q = cv2.GaussianBlur(cv2.remap(q, mx, np.tile(ys[:, None], (1, W)), cv2.INTER_LINEAR), (0, 0), 3)
        ustune(k, q[..., :3] // 2, q[..., 3].astype(np.float32) / 255 * .55, 0, 1400)
        M = cv2.getRotationMatrix2D((540, 1000), ac, .92); M[0, 2] += bx - 540; M[1, 2] += by - 1000
        lx, ly = M @ np.array([540 + 148, 960 - 78, 1])
        isik_ekle(k, (255, 190, 100), s.pr * (.55 + .06 * math.sin(t * 6)), int(lx) - 150, int(ly) - 150)
        q = cv2.warpAffine(s.kay, M, (W, H), flags=cv2.INTER_LINEAR)[1200:1650]; ustune(k, q[..., :3], q[..., 3].astype(np.float32) / 255, 0, 1200)
        return k
class Istasyon:
    odak = (520, 1500); yakin = 0.07; HIZ = 520; GIRIS = 2.2
    def __init__(s, r, sure, kapanis):
        s.arka = oku('istasyon_arka')[..., :3]; o = oku('istasyon_on'); s.on = o[..., :3]; s.oa = o[..., 3].astype(np.float32) / 255
        q = oku('istasyon_tren').astype(np.float32); q[..., :3] *= q[..., 3:] / 255  # hareket bulanıklığı için ön çarpım
        q = cv2.blur(q, (15, 1)); s.ta = q[..., 3] / 255; s.trgb = q[..., :3] / np.maximum(s.ta[..., None], 1e-3)
        s.pr = parilti(7); s.hale = parilti(380); s.sut = (np.exp(-((np.arange(300) - 30) / 110.) ** 2)[:, None] * np.ones((1, W))).astype(np.float32)
        s.yil = [(int(r.integers(30, 1050)), int(r.integers(30, 820)), r.uniform(.5, 1.6), r.uniform(0, 6)) for _ in range(28)]
        s.dk = int(r.integers(5, 55)); s.sa = int(r.integers(0, 12))
        s.toz = [(float(r.uniform(700, 1050)), float(r.uniform(900, 1500)), float(r.uniform(.4, 1)), float(r.uniform(0, 6))) for _ in range(26)]
    def ciz(s, t):
        k = s.arka.copy()
        for x, y, h, f in s.yil: isik_ekle(k, (230, 236, 240), s.pr * (.3 + .35 * math.sin(t * h * 2 + f)), x, y)
        bas = int(W - s.HIZ * (t - s.GIRIS)); gen = s.ta.shape[1]; var = -gen < bas < W
        if var: ustune(k, s.trgb, s.ta, bas, 1168 + int(round(1.2 * math.sin(t * 23))))
        ustune(k, s.on, s.oa)
        if var:  # geçen pencerelerin perona vuran ışığı
            x = np.arange(W) - bas; ic = ((x > 0) & (x < gen)).astype(np.float32); d = cv2.blur((ic * (.55 + .45 * np.sin(x / 88 * 2 * np.pi)))[None].astype(np.float32), (41, 1))
            isik_ekle(k, (255, 200, 120), s.sut * d * .30, 0, 1462)
        for uz, kal, ac in ((34, 9, (s.sa + s.dk / 60) * 30), (52, 6, (s.dk + t / 60) * 6), (56, 3, math.floor(t) * 6 + 6 * yum((t % 1) * 9))):
            a = math.radians(ac); c = (168, 48, 40) if kal == 3 else (34, 34, 36)
            cv2.line(k, (int(190 - math.sin(a) * 10), int(960 + math.cos(a) * 10)), (int(190 + math.sin(a) * uz), int(960 - math.cos(a) * uz)), c, kal, cv2.LINE_AA)
        cv2.circle(k, (190, 960), 7, (34, 34, 36), -1, cv2.LINE_AA)
        isik_ekle(k, (255, 205, 130), s.hale * (.13 + .015 * math.sin(t * 2.3) + .01 * math.sin(t * 8.1)), 876 - 380, 930 - 380)
        for x, y, z, f in s.toz:
            xx = x + 22 * math.sin(t * .4 * z + f); yy = y - (t * 9 * z) % 200; g = max(0, 1 - math.hypot(xx - 876, yy - 990) / 330)
            isik_ekle(k, (255, 232, 190), s.pr * g * .6, int(xx), int(yy))
        return k
SAHNELER = dict(istasyon=Istasyon, pencereler=Pencereler, masa=Masa, cam=Cam, bank=Bank, deniz=Deniz)

# ------------------------------------------------------------------ yazı
def kir(metin, font, gen):
    """Satırları dengeli böler: en az satır, en dar genişlik; tek kelimelik son satırı önler."""
    k = metin.split(); en = font.getlength
    def bol(g):
        s, c = [], ''
        for w in k:
            y = (c + ' ' + w).strip()
            if en(y) <= g or not c: c = y
            else: s.append(c); c = w
        return s + [c]
    n = len(bol(gen)); g = gen
    while g > 220 and len(bol(g - 10)) == n and max(map(en, bol(g - 10))) <= g - 10: g -= 10
    return bol(g)

class Kart:
    def __init__(s, metin, font, boy, renk, y_orta, bas, son, ilk=False, aralik=1.22):
        s.bas, s.son, s.ilk = bas, son, ilk; f = ImageFont.truetype(os.path.join(YAZI, font), boy)
        sat = kir(metin, f, 860); lh = boy * aralik; y = y_orta - lh * len(sat) / 2; s.k = []; i = 0; bos = f.getlength(' ')
        for l in sat:
            x = (W - f.getlength(l)) / 2
            for w in l.split():
                g = int(f.getlength(w)) + 60; h = int(boy * 1.7) + 40
                a = Image.new('L', (g, h), 0); ImageDraw.Draw(a).text((30, 30), w, font=f, fill=255); a = np.asarray(a, np.float32) / 255
                go = cv2.GaussianBlur(a, (0, 0), 14)
                s.k.append((a, np.clip(go * 1.5, 0, 1) * .55, int(x) - 30, int(y) - 30, i)); x += f.getlength(w) + bos; i += 1
            y += lh
        s.renk = np.array(renk, np.float32)
    def ciz(s, kare, t):
        if t < s.bas or t > s.son: return
        c = 1 - yum((t - (s.son - .35)) / .35)
        for a, go, x, y, i in s.k:
            g = (1. if s.ilk else yum((t - s.bas - i * .085) / .42)) * c
            if g <= .003: continue
            yy = y + int(round((1 - g) * 14)) if not s.ilk else y
            ustune(kare, np.array([6, 10, 14]), go * g, x, yy + 3); ustune(kare, s.renk, a * g, x, yy)

def plan(m):
    """Okuma hızına göre kart süreleri (sn)."""
    n = lambda x: len(x.split()); t = 0; o = []
    d = max(2.5, 1.0 + n(m['kanca']) / 2.9); o.append((t, t + d)); t += d
    for s in m['satirlar']:
        d = max(2.3, 1.15 + n(s) / 2.7); o.append((t, t + d)); t += d
    d = max(3.8, 2.4 + n(m['kapanis']) / 2.7); o.append((t, t + d)); return o, t + d

def kartlar(m, ad):
    p, sure = plan(m); krem = (250, 243, 228); K = []
    uz = len(m['kanca']); K.append(Kart(m['kanca'], 'YoungSerif-Regular.ttf', 112 if uz < 30 else 100 if uz < 44 else 90, krem, 560, *p[0], ilk=True, aralik=1.16))
    for s, (a, b) in zip(m['satirlar'], p[1:]): K.append(Kart(s, 'CrimsonPro-Regular.ttf', 94, krem, 570, a, b, aralik=1.1))
    a, b = p[-1]; K.append(Kart(m['kapanis'], 'YoungSerif-Regular.ttf', 90, (255, 214, 140), 560, a, b + 9, aralik=1.18))
    if ad: K.append(Kart(ad, 'CrimsonPro-Italic.ttf', 46, (232, 226, 212), 790, a + 1.0, b + 9))
    return K, p, sure

def uret(m, cikti, ad='', kareler=None):
    """kareler verilirse yalnızca o saniyelerin görüntüsünü döndürür (deneme için)."""
    r = np.random.default_rng(m['no'] * 77 + 5); K, p, sure = kartlar(m, ad); S = SAHNELER[m['sahne']](r, sure, p[-1][0])
    gren = [r.normal(0, 2.2, (H, W, 1)).astype(np.float32) for _ in range(4)]; gp = [np.clip(g, 0, 20).astype(np.uint8).repeat(3, 2) for g in gren]; gn = [np.clip(-g, 0, 20).astype(np.uint8).repeat(3, 2) for g in gren]
    ox, oy = S.odak; dg = np.zeros((H, W), np.float32); dg[:] = (np.exp(-((np.arange(H) - 560) / 330.) ** 2) * .26)[:, None]
    def kare(i):
        t = i / FPS; k = S.ciz(t); z = 1 + S.yakin * yum(t / sure) ; k = cv2.warpAffine(k, np.float32([[z, 0, ox * (1 - z)], [0, z, oy * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR)
        k = (k * (1 - dg[..., None])).astype(np.uint8)
        for c in K: c.ciz(k, t)
        j = (i // 2) % 4; return cv2.subtract(cv2.add(k, gp[j]), gn[j])
    if kareler is not None: return [kare(int(t * FPS)) for t in kareler], p, sure
    with tempfile.TemporaryDirectory() as g:
        ses = os.path.join(g, 'ses.wav'); muzik.uret(ses, sure, m['sahne'], m['no']); gec = os.path.join(g, 'v.mp4')
        q = subprocess.Popen([ffmpeg(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', ses,
             '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '48000', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '9M', '-bufsize', '14M', '-pix_fmt', 'yuv420p',
             '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-g', '60', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', gec], stdin=subprocess.PIPE)
        for i in range(int(sure * FPS)): q.stdin.write(kare(i).tobytes())
        q.stdin.close()
        if q.wait(): raise RuntimeError('video kodlanamadı')
        shutil.move(gec, cikti)
    return sure
