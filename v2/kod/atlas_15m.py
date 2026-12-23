"""Atlasın görüntülerini GEM-15'in asıl 15 m çözünürlüğünden üretir. `bolge`: Kapadokya karoları ve 30 m yükseklik; `pencere`: 132 dünya penceresi; `birlestir`: bunların yükseklik dosyaları; `kucuk`: artifact'e giden 30 m kopyalar.
Artifact bir sürümde en çok 512 dosya tuttuğu için yükseklikler altı kaldera bir dosyada, karolar 1890-3780 pikseldir.
Opus'a giden görüntüler 40 m/pikseldi ve değişmedi; buradakiler yalnız gösterim içindir. Küçük veri boşlukları (<1 km²) komşu değerlerle doldurulur."""
import concurrent.futures as cf, sys
from PIL import Image
from ortak import *
WEB = V2 / 'web'; A, G, P = WEB / 'a', WEB / 'g', WEB / 'p'; N15 = 4032      # 60,48 km / 15 m

def oku15(epsg, x, y, w, n):
    """GEM-15'i genel görünüm kullanmadan, asıl pikselinden okur."""
    t = from_origin(x - w / 2, y + w / 2, w / n, w / n); z = np.full((n, n), np.nan, 'float32'); a, b, c, d = cevir(epsg, 4326).transform_bounds(x - w / 2, y - w / 2, x + w / 2, y + w / 2)
    for la in range(math.floor(b), math.ceil(d)):
        for lo in range(math.floor(a), math.ceil(c)):
            u = karo_url(la, (lo + 180) % 360 - 180)
            if not var(u): continue
            with rio.Env(**ENV), rio.open('/vsicurl/' + u) as ds:
                reproject(rio.band(ds, 1), z, dst_transform=t, dst_crs=f'EPSG:{epsg}', src_nodata=np.nan, dst_nodata=np.nan, init_dest_nodata=False, resampling=Resampling.bilinear)
    return z

def doldur(z, m, enb=1e6):
    """Boşlukları en yakın değerle doldurup yumuşatır; ikinci çıktı 'enb' m²'den büyük boşluklar."""
    bos = su(z)
    if not bos.any(): return z, bos
    i = distance_transform_edt(bos, return_distances=False, return_indices=True); d = z[tuple(i)]; y = cv2.GaussianBlur(d, (0, 0), 4); d[bos] = y[bos]
    _, et, st, _ = cv2.connectedComponentsWithStats(bos.astype(np.uint8)); return d, bos & (st[et, 4] * m * m > enb)

def pencere(o):
    from atlas_veri import kodla
    (VERI / 'atlas_h').mkdir(exist_ok=True); k, p = o['k'], o['p']; f = VERI / f"atlas_h/{o['id']}_{o['t']}.webp"
    if f.exists() and (P / f'{k}_l.webp').exists(): return k
    z, b = doldur(oku15(p['epsg'], p['x'], p['y'], W, N15), 15)
    for ad, v in (('h', 'height'), ('l', 'local')):
        im = ciz(z, 15, v); im[b] = (96, 104, 108); Image.fromarray(im).save(P / f'{k}_{ad}.webp', quality=74, method=5)
    x0, y0, S = (round(v * 1000 / 15) for v in o['kes']); q = np.where(b, np.nan, z)[y0:y0 + S, x0:x0 + S]; kodla(cv2.resize(q, (504, 504), interpolation=cv2.INTER_AREA), f); return k

def kesim(o, t):
    """3B ve profil için yükseklik karesi (km): kalderanın 2,6 katı, en az 13 km; kontrolde Opus'un ilk çizimi ya da orta."""
    S = min(60.48, max(13, 2.6 * o['D'])); e = o[t]['e']; x, y = (o['h'] if t == 'P' else e[0][:2] if e else (756, 756)); return [round(min(60.48 - S, max(0, v / 25 - S / 2)), 3) for v in (x, y)] + [round(S, 3)]

def pencereler():
    O = al(WEB / 'data/dunya.json')['saha']; L = {o['kod']: o for o in al(SONUC / 'pencereler.json')}; T = [dict(id=o['id'], t=t, k=o[t]['k'], p=L[o[t]['k']], kes=kesim(o, t)) for o in O for t in 'PC']; print(len(T), 'pencere', flush=True)
    with cf.ProcessPoolExecutor(3) as ex:
        for i, k in enumerate(ex.map(pencere, T)):
            if i % 10 == 9: print(i + 1, k, flush=True)
    birlestir()

def birlestir():
    """a/h_<n>.webp: dunya.json sırasıyla altışar kaldera, her satırda solda kaldera, sağda kontrol penceresi."""
    O = al(WEB / 'data/dunya.json')['saha']
    for n in range(0, len(O), 6):
        c = Image.new('RGB', (1008, 504 * len(O[n:n + 6])))
        for r, o in enumerate(O[n:n + 6]):
            for i, t in enumerate('PC'): c.paste(Image.open(VERI / f"atlas_h/{o['id']}_{t}.webp"), (504 * i, 504 * r))
        c.save(A / f'h_{n // 6}.webp', 'WEBP', lossless=True, method=6, exact=True)

def kucult(f): Image.open(P / f).convert('RGB').resize((2016, 2016), Image.LANCZOS).save(P / 'yayin' / f, 'WEBP', quality=78, method=6)

def kucuk():
    """p/yayin: dünya pencerelerinin artifact'e giden 30 m'lik kopyaları. Artifact'in bir sürümü en çok 256 MiB; öncelik Kapadokya'nın (kullanıcı kararı)."""
    (P / 'yayin').mkdir(exist_ok=True); [f.unlink() for f in (P / 'yayin').iterdir()]
    with cf.ProcessPoolExecutor(3) as ex: list(ex.map(kucult, [f.name for f in P.glob('P*.webp')], chunksize=4))
    print('yayin', sum(f.stat().st_size for f in (P / 'yayin').iterdir()) / 1e6)

def yukseklik15(z):
    """3B için 15 m yükseklik, arazi2 ile aynı 3 x 4 karo."""
    from atlas_veri import kodla
    for i in range(4):
        for j in range(3): kodla(z[i * 1890:i * 1890 + 1890, j * 3780:j * 3780 + 3780], A / f'yuk2_{i}_{j}.webp')

def bolge():
    from atlas_veri import TIF, arazi, dtm, kodla
    z4 = dtm(120)[0]; lo, hi = np.percentile(z4, [.5, 99.85]); z = TIF.read(1).astype('float32'); z = np.where(z == TIF.nodata, np.nan, z) if TIF.nodata is not None else z; z, b = doldur(z, 15, 2e6); assert z.shape == (7560, 11340)
    for ad, im in (('arazi', arazi(z, 15, lo, hi, 1.9)), ('yerel', (ciz(z, 15, 'local') * np.float32([.8, .82, .84])).astype(np.uint8))):
        im[b] = (30, 62, 84); im = Image.fromarray(im); im.resize((5670, 3780), Image.LANCZOS).save(VERI / f'atlas_{ad}_30m.png'); q = Image.open(VERI / f'atlas_{ad}_30m.png')
        for s, r, TY, w in (('2', im, 4, 3780), ('1', q, 2, 1890)):      # 15 m ve 30 m, üç sütun
            for i in range(TY):
                for j in range(3): r.crop((j * w, i * 1890, j * w + w, i * 1890 + 1890)).save(A / f'{ad}{s}_{i}_{j}.webp', quality=84, method=5)
        q.close(); (VERI / f'atlas_{ad}_30m.png').unlink()
    yukseklik15(z); y = cv2.resize(z, (5670, 3780), interpolation=cv2.INTER_AREA)
    for i in range(2):
        for j in range(3): kodla(y[i * 1890:i * 1890 + 1890, j * 1890:j * 1890 + 1890], A / f'yuk_{i}_{j}.webp')

if __name__ == '__main__':
    if 'bolge' in sys.argv: bolge()
    if 'pencere' in sys.argv: pencereler()
    if 'birlestir' in sys.argv: birlestir()
    if 'kucuk' in sys.argv: kucuk()
    if 'yuk15' in sys.argv:
        from atlas_veri import TIF
        q = TIF.read(1).astype('float32'); yukseklik15(doldur(np.where(q == TIF.nodata, np.nan, q) if TIF.nodata is not None else q, 15, 2e6)[0])
    for d in (A, G, P): L = [f.stat().st_size for f in d.iterdir() if f.is_file()]; print(d.name, len(L), sum(L) / 1e6)
