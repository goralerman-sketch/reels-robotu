"""Sıradaki videoyu hazırlar ve resmî Instagram API'siyle sayfada yayınlar.

  python -m robot.paylas --deneme     yayınlamadan yalnızca video üretir
  python -m robot.paylas              hazırlar, saatini bekler, yayınlar
  python -m robot.paylas --hemen      saati beklemeden yayınlar
  python -m robot.paylas --baglanti   anahtar doğru sayfaya bağlı mı diye bakar, yayınlamaz
"""
import argparse, base64, datetime as dt, hashlib, json, os, subprocess, sys, tempfile, time
from zoneinfo import ZoneInfo
import requests
from . import video

KOK = video.KOK
# Meta iki tür anahtar verir: 'EAA...' (Unified login, süresiz) ve 'IG...' (Instagram login, 60 günlük)
ortak = lambda t: t.startswith('EAA')
def api(t): return os.environ.get('IG_API') or ('https://graph.facebook.com/v27.0' if ortak(t) else 'https://graph.instagram.com/v26.0')
D = lambda *p: os.path.join(KOK, *p)
oku = lambda p: json.load(open(D(p), encoding='utf-8'))
def yaz(p, v):
    with open(D(p), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1)

class Hata(Exception): pass

# ---- 60 günlük anahtarı robot haftada bir yeniler ve şifreli saklar; süresiz anahtara dokunmaz
def _kilit(ilk):
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.scrypt(ilk.encode(), salt=b'reels-robotu', n=2**14, r=8, p=1, dklen=32)))
def anahtar(durum, simdi):
    ilk = os.environ.get('IG_TOKEN', '').strip()
    if not ilk: raise Hata('IG_TOKEN tanımlı değil. GitHub deposunda Settings > Secrets and variables > Actions altına ekleyin.')
    if ortak(ilk): return ilk
    iz = hashlib.sha256(ilk.encode()).hexdigest()[:12]; k = durum.get('anahtar') or {}
    if k.get('iz') != iz:  # ilk kurulum ya da elle yenilenmiş anahtar
        durum['anahtar'] = dict(iz=iz, tarih=simdi.isoformat()); return ilk
    t = _kilit(ilk).decrypt(k['deger'].encode()).decode() if k.get('deger') else ilk
    if simdi - dt.datetime.fromisoformat(k['tarih']) > dt.timedelta(days=7):
        try:
            c = requests.get(api(t).rsplit('/', 1)[0] + '/refresh_access_token', params=dict(grant_type='ig_refresh_token', access_token=t), timeout=30)
            c.raise_for_status(); t = c.json()['access_token']
            durum['anahtar'] = dict(iz=iz, tarih=simdi.isoformat(), deger=_kilit(ilk).encrypt(t.encode()).decode())
            print('Erişim anahtarı yenilendi.')
        except (requests.RequestException, KeyError, ValueError) as e:
            print('::warning::Erişim anahtarı yenilenemedi, sonraki paylaşımda tekrar denenecek:', type(e).__name__)
    return t

def istek(yontem, yol, t, **veri):
    c = requests.request(yontem, f'{api(t)}/{yol}', headers={'Authorization': f'Bearer {t}'}, timeout=60, **({'params': veri} if yontem == 'GET' else {'data': veri}))
    try: j = c.json()
    except ValueError: j = {}
    if c.status_code >= 400 or 'error' in j:
        e = j.get('error', {}); raise Hata(f"Instagram isteği reddetti ({c.status_code}): {e.get('error_user_msg') or e.get('message') or 'bilinmeyen hata'}")
    return j

def git(*a, cwd=KOK): return subprocess.run(['git', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
def adres_ver(dosya, no):
    """Instagram videoyu herkese açık bir adresten çeker: geçici 'video' dalına koyar."""
    hazir = os.environ.get('VIDEO_ADRESI')
    if hazir: return [hazir]
    depo = os.environ['GITHUB_REPOSITORY']; ad = f'reels-{no}-{int(time.time())}.mp4'
    with tempfile.TemporaryDirectory() as g:
        subprocess.run(['cp', dosya, os.path.join(g, ad)], check=True)
        git('init', '-q', '-b', 'video', cwd=g); git('add', '.', cwd=g)
        git('-c', 'user.name=reels-robotu', '-c', 'user.email=robot@users.noreply.github.com', 'commit', '-qm', 'video', cwd=g)
        kimlik = git('config', '--get', 'http.https://github.com/.extraheader') if os.environ.get('GITHUB_ACTIONS') and not os.environ.get('GH_TOKEN') else ''
        ek = ['-c', f'http.https://github.com/.extraheader={kimlik}'] if kimlik else []
        hedef = f"https://x-access-token:{os.environ['GH_TOKEN']}@github.com/{depo}.git" if os.environ.get('GH_TOKEN') else f'https://github.com/{depo}.git'
        try: git(*ek, 'push', '-qf', hedef, 'video', cwd=g)
        except subprocess.CalledProcessError: raise Hata('Video GitHub deposuna yüklenemedi. Deponun Actions izinlerinde "Read and write" açık olmalı.')
        im = git('rev-parse', 'HEAD', cwd=g)
    return [f'https://raw.githubusercontent.com/{depo}/{im}/{ad}', f'https://cdn.jsdelivr.net/gh/{depo}@{im}/{ad}']

def sayfa_bul(t, ad):
    """Anahtarın bağlı olduğu sayfayı bulur; ayarlardaki sayfa değilse durur."""
    ad = ad.lstrip('@').lower()
    if ortak(t): l = [(x['id'], x.get('username', '')) for x in istek('GET', 'me/assigned_instagram_accounts', t, fields='id,username').get('data', [])]
    else: k = istek('GET', 'me', t, fields='user_id,username'); l = [(k.get('user_id') or k['id'], k.get('username', ''))]
    if not l: raise Hata('Anahtar çalışıyor ama hiçbir Instagram sayfasına bağlı değil. Anahtarı alırken sayfanı işaretle.')
    u = [x for x in l if not ad or x[1].lower() == ad]
    if not u: raise Hata(f"Anahtar başka bir sayfaya bağlı: {', '.join(x[1] for x in l)}. Beklenen: {ad}")
    print('Sayfa:', u[0][1]); return u[0][0]

def yayinla(t, uid, adresler, aciklama, bekle=20, son=None):
    hata = None
    for adres in adresler:
        try:
            k = istek('POST', f'{uid}/media', t, media_type='REELS', video_url=adres, caption=aciklama, share_to_feed='true')['id']
            for _ in range(45):
                s = istek('GET', k, t, fields='status_code,status'); kod = s.get('status_code')
                if kod == 'FINISHED': break
                if kod in ('ERROR', 'EXPIRED'): raise Hata(f"Video işlenemedi: {s.get('status', kod)}")
                time.sleep(bekle)
            else: raise Hata('Instagram videoyu zamanında işlemedi.')
        except Hata as e: hata = e; print('::warning::', e); continue
        if son: son()
        return istek('POST', f'{uid}/media_publish', t, creation_id=k)['id']
    raise hata

def sonraki_saat(ayar, simdi):
    """Şu andan sonraki en yakın paylaşım saati (GitHub gecikirse 90 dk'ya kadar kaçmış saat de sayılır)."""
    o = []
    for g in (0, 1):
        for s in ayar['saatler']:
            h, m = map(int, s.split(':')); o.append((simdi + dt.timedelta(days=g)).replace(hour=h, minute=m, second=0, microsecond=0))
    return min(x for x in sorted(o) if x > simdi - dt.timedelta(minutes=90))

def aciklama(m): return m['aciklama'] + '\n\n' + ' '.join('#' + e for e in m['etiket'][:5])

def main():
    p = argparse.ArgumentParser(); p.add_argument('--deneme', action='store_true'); p.add_argument('--hemen', action='store_true'); p.add_argument('--baglanti', action='store_true'); p.add_argument('--no', type=int); a = p.parse_args()
    ayar, metin, durum = oku('ayarlar.json'), oku('icerik/metinler.json'), oku('durum.json')
    simdi = dt.datetime.now(ZoneInfo(ayar['saat_dilimi']))
    if a.baglanti:
        sayfa_bul(anahtar(durum, simdi), ayar.get('sayfa_adi', '')); print('Bağlantı tamam. Paylaşımlar saatinde başlayacak.'); return
    kalan = [m for m in metin if m['no'] not in durum['paylasilan']]
    m = next((x for x in metin if x['no'] == a.no), None) if a.no else (kalan[0] if kalan else None)
    if not m: raise Hata('Paylaşılacak metin kalmadı. icerik/metinler.json dosyasına yeni metin ekleyin.')
    hedef = sonraki_saat(ayar, simdi); dilim = hedef.strftime('%Y-%m-%d %H:%M')
    if not (a.deneme or a.hemen):
        if any(k.get('dilim') == dilim for k in durum['kayit']): print(dilim, 'paylaşımı zaten yapılmış.'); return
        if hedef - simdi > dt.timedelta(hours=3): print('Sıradaki paylaşım', dilim, '- henüz erken.'); return
    if not (a.deneme or a.hemen) and not os.environ.get('IG_TOKEN', '').strip():
        print('::notice::Kurulum bitmedi: IG_TOKEN eklenince paylaşımlar kendiliğinden başlar.'); return
    if not a.deneme: t = anahtar(durum, simdi); uid = sayfa_bul(t, ayar.get('sayfa_adi', ''))  # sorun varsa video üretmeden önce söyle
    os.makedirs(D('cikti'), exist_ok=True); dosya = D('cikti', f"reels-{m['no']}.mp4")
    sure = video.uret(m, dosya, ayar.get('sayfa_adi', '')); print(f"Video hazır: no {m['no']}, {sure:.0f} sn, {os.path.getsize(dosya)/1e6:.1f} MB")
    if a.deneme: print(aciklama(m)); return
    def bekle_saati():
        if a.hemen: return
        k = (hedef - dt.datetime.now(hedef.tzinfo)).total_seconds()
        if k > 0: print(f'{dilim} bekleniyor ({k/60:.0f} dk)', flush=True); time.sleep(k)
    kimlik = yayinla(t, uid, adres_ver(dosya, m['no']), aciklama(m), int(os.environ.get('BEKLE', 20)), bekle_saati)
    if m['no'] not in durum['paylasilan']: durum['paylasilan'].append(m['no'])
    durum['kayit'] = (durum['kayit'] + [dict(no=m['no'], dilim='elle' if a.hemen else dilim, zaman=dt.datetime.now(hedef.tzinfo).isoformat(timespec='seconds'), gonderi=kimlik)])[-200:]
    yaz('durum.json', durum); print('Yayınlandı:', kimlik)
    k = len([x for x in metin if x['no'] not in durum['paylasilan']])
    if k <= ayar['azalinca_uyar']: print(f'::warning::Yalnızca {k} metin kaldı. Yeni metin ekleme zamanı.')

if __name__ == '__main__':
    try: main()
    except Hata as e: print('::error::' + str(e)); sys.exit(1)
