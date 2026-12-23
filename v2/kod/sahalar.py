"""CCDB'den pozitif sahaları seçer, her birine engebesi eşleştirilmiş kalderasız kontrol penceresi bulur."""
import concurrent.futures, re, sys
import numpy as np, pandas as pd
from ortak import *

TOHUM = 20261222
CCDB = VERI / 'ccdb' / 'CCDB4_zenodo.xls'
GVP = [V2.parent / 'data' / f for f in ('GVP_Holocene.geojson', 'GVP_Pleistocene.geojson')]
DEVIR = dict(holocene=.005, pleistocene=.5, pliocene=4, miocene=14, oligocene=28, eocene=45)


def milyon_yil(yas, devir):
    s = str(yas).replace(',', '.').replace('–', '-').lower()
    m = [float(q) for q in re.findall(r'\d+\.?\d*', s)]
    for k, v in DEVIR.items():               # "Mid Pleistocene (11.2 - 16.4 Ma)" gibi kendisiyle çelişen kayıtlar
        if k in s and k == str(devir).lower() and not (m and 'ma' in s and .2 < m[0] / v < 5): return v
    if not m: return np.nan
    v = np.mean(m[:2]) if '-' in s and len(m) > 1 else m[0]
    if 'ma' in s: return v
    if 'ka' in s: return v / 1000
    if re.search(r'bp|yr|a\. ?d|a\.c|\bad\b|year', s): return v / 1e6 if v > 100 else .005
    return np.nan


def katalog():
    import xlrd
    s = xlrd.open_workbook(CCDB).sheet_by_name('Calderas')
    d = pd.DataFrame([s.row_values(r) for r in range(1, s.nrows)], columns=s.row_values(0))
    say = lambda k: pd.to_numeric(d[k].astype(str).str.replace(',', '.').str.extract(r'(-?\d+\.?\d*)')[0], errors='coerce')
    d['lat'], d['lon'], a, b = say('Latitude'), say('Longitude'), say('Max_diameter (km)'), say('Min_diameter (km)')
    d['D'] = np.sqrt(a * b.fillna(a)); d['ma'] = [milyon_yil(x, y) for x, y in zip(d.Age, d['Age epoch'])]
    yuvarlak = lambda v: abs(abs(v) * 12 - np.round(abs(v) * 12)) < .0024
    d['kaba'] = yuvarlak(d.lat) & yuvarlak(d.lon)
    return d


def uzaklik(lon, lat, L, B):
    a = np.radians
    h = np.sin(a(B - lat) / 2) ** 2 + np.cos(a(lat)) * np.cos(a(B)) * np.sin(a(L - lon) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(h))


def pozitifler(d):
    q = d[d.D.between(5, 45) & d.lat.notna() & (d.ma < 70) & ~d.kaba]
    tr = q.lat.between(36, 42) & q.lon.between(27.2, 45); q = q[~tr | q.CALDERA.eq('Bodrum')]   # Bodrum merkezi Kos (Yunanistan)
    tut = []
    for r in q.sort_values('ma').itertuples():
        if all(uzaklik(r.lon, r.lat, t.lon, t.lat) > 40 for t in tut): tut.append(r)
    p = pd.DataFrame(tut); p['grup'] = pd.cut(p.ma, [0, .1, 2.6, 23, 70], labels=['G1', 'G2', 'G3', 'G4']).astype(str)
    rng = np.random.default_rng(TOHUM)
    out = [g.sample(min(28, len(g)), random_state=rng) if k in ('G1', 'G2') else g for k, g in p.groupby('grup')]
    p = pd.concat(out).reset_index(drop=True)
    print('aday havuzu', q.shape[0], '| bağımsız', len(tut), '| seçilen', p.grup.value_counts().sort_index().to_dict())
    return p


def engebe(z, k=8):
    """Yükseklik standart sapması ve ~2 km'lik yerel rölyef."""
    a = z[np.isfinite(z)]
    if a.size < 100: return np.nan, np.nan
    b = np.nan_to_num(z, nan=float(a.mean())).astype('float32'); c = np.ones((k + 1, k + 1), np.uint8)
    return np.log(a.std() + 5), np.log((cv2.dilate(b, c) - cv2.erode(b, c)).mean() + 5)


def esle(t):
    i, r, yasak = t
    f = VERI / 'eslesme' / f'K{i:03}.json'
    if f.exists(): return al(f)
    rng = np.random.default_rng(TOHUM + i + 1)
    epsg = utm(r['lon'], r['lat']); x, y = cevir(4326, epsg).transform(r['lon'], r['lat'])
    s = max(0, min(12000, W / 2 - r['D'] * 500 - 1500)); ox, oy = rng.uniform(-s, s, 2)
    px, py = x - ox, y - oy                                   # pencere merkezi; kaldera (ox, oy) kaymış durur
    G, H = 240, 260000; n = 2 * H // G
    z = oku(epsg, x, y, 2 * H, n, 3); m = su(z); h = W // 2 // G
    def kes(cx, cy):
        j, k = int((cx - x + H) / G), int((y + H - cy) / G); sl = np.s_[k - h:k + h, j - h:j + h]
        return z[sl], m[sl].mean()
    q, eksik = kes(px, py); hedef = engebe(q)
    out = dict(id=f'K{i:03}', epsg=epsg, **r, ox=ox, oy=oy, x=px, y=py, eksik=float(eksik), engebe=[float(v) for v in hedef])
    if eksik <= .2:
        yx, yy = cevir(4326, epsg).transform(yasak[:, 0], yasak[:, 1]); ad = []
        for _ in range(3000):
            a, u = rng.uniform(0, 2 * np.pi), rng.uniform(70e3, 220e3); cx, cy = x + u * np.sin(a), y + u * np.cos(a)
            if np.any((abs(yx - cx) < W / 2 + 5000) & (abs(yy - cy) < W / 2 + 5000)): continue
            q, e = kes(cx, cy)
            if e > min(.2, eksik + .05): continue
            v = engebe(q)
            if np.isfinite(v).all(): ad.append((abs(v[0] - hedef[0]) + abs(v[1] - hedef[1]), cx, cy, float(e), v))
            if len(ad) >= 250: break
        if len(ad) >= 20:
            u, cx, cy, e, v = min(ad)
            out['kontrol'] = dict(x=cx, y=cy, eksik=e, engebe=[float(k) for k in v], fark=float(u), havuz=len(ad))
    yaz(f, out); print(out['id'], r['ad'], r['grup'], f"eksik {eksik:.2f}", out.get('kontrol', {}).get('fark', 'KONTROL YOK'), flush=True)
    return out


if __name__ == '__main__':
    d = katalog(); p = pozitifler(d)
    kal = [g['geometry']['coordinates'][:2] for f in GVP for g in al(f)['features'] if g['geometry']
           and 'aldera' in json.dumps(g['properties'])]
    yasak = np.array([[a, b] for a, b in zip(d.lon, d.lat) if np.isfinite(a + b)] + kal)
    print('yasak merkez', len(yasak), '(CCDB + GVP kaldera', len(kal), ')')
    isler = [(i + 1, dict(ad=r.CALDERA, lon=r.lon, lat=r.lat, ma=float(r.ma), D=float(r.D), grup=r.grup), yasak)
             for i, r in enumerate(p.itertuples())]
    with concurrent.futures.ThreadPoolExecutor(8) as ex: son = list(ex.map(esle, isler))
    yaz(SONUC / 'sahalar.json', son)
    print('tam çift', sum('kontrol' in s for s in son), '/', len(son))
