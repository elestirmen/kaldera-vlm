"""web/ klasöründeki atlasın harita karoları, yükseklik dosyaları ve kayıtlarını üretir. Girdiler sonuc/, veri/ ve ilk çalışmanın çıktılarıdır."""
import collections, sys
import geopandas as gpd, numpy as np, pandas as pd, rasterio
from PIL import Image
from rasterio.enums import Resampling as RS
from scipy.ndimage import gaussian_filter, map_coordinates
from ortak import *
import opus, sayfa_veri as SV          # karoların ve pencerelerin 15 m'lik sürümünü atlas_15m.py üretir; bu betiğin karolar() ve pencere_yukseklik() çıktıları onun altında kalan kaba basamaktır
from kapadokya import B
from sayisal import YARICAP
WEB = V2 / 'web'; A, DV = WEB / 'a', WEB / 'data'; A.mkdir(exist_ok=True); KK = V2.parent
Y = SV.Y; YK = SV.YK; KIM = SV.KIM; L = SV.L; son = SV.son; sak = SV.sak
X = lambda x, y: [round((x - B[0]) / 1000, 2), round((B[3] - y) / 1000, 2)]
RAMPA = [(24, 47, 58), (38, 68, 74), (66, 94, 86), (106, 118, 92), (148, 136, 100), (178, 152, 116), (214, 196, 168), (246, 243, 236)]
TIF = rasterio.open(KK / 'results/GEM15_DTM_UTM36N.tif')
def dtm(m):
    """Boşlukları doldurulmuş yükseklik; ikinci çıktı 2 km²'den büyük boşluklar, yani göl ve baraj."""
    n = (round((B[3] - B[2]) / m), round((B[1] - B[0]) / m)); z = TIF.read(1, out_shape=n, resampling=RS.average).astype('float32'); bos = ~np.isfinite(z) | (z == (TIF.nodata if TIF.nodata is not None else np.nan))
    i = distance_transform_edt(bos, return_distances=False, return_indices=True); z = z[tuple(i)]; _, et, st, _ = cv2.connectedComponentsWithStats(bos.astype(np.uint8)); return z, bos & (st[et, 4] * m * m > 2e6)

def golge(z, m, k=1.):
    """Üç yönden ışık ve eğim karartması."""
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), .7), m); gx, gy = gx * k, gy * k; n = np.sqrt(1 + gx ** 2 + gy ** 2); t = 0
    for az, w in ((315, .62), (270, .19), (0, .19)):
        a, h = np.radians(az), np.radians(38); t = t + w * np.clip((np.sin(h) - np.cos(h) * (gx * np.sin(a) - gy * np.cos(a))) / n, 0, 1)
    return t / np.sin(np.radians(38)), np.hypot(gx, gy)

def arazi(z, m, lo, hi, k):
    t, s = golge(z, m, k); q = np.clip((z - lo) / (hi - lo), 0, 1) ** .8; lut = np.stack([np.interp(np.arange(256), np.linspace(0, 255, len(RAMPA)), c) for c in np.array(RAMPA).T], -1)
    return np.clip(lut[(q * 255).astype(np.uint8)] * np.clip(.1 + .92 * t, .16, 1.5)[..., None], 0, 255).astype(np.uint8)

def karolar():
    (z, g1), (z4, g4) = dtm(30), dtm(120); lo, hi = np.percentile(z4, [.5, 99.85]); im = arazi(z, 30, lo, hi, 2.2); yer = (ciz(z, 30, 'local') * np.float32([.8, .82, .84])).astype(np.uint8); k4 = arazi(z4, 120, lo, hi, 3.2)
    for q, m in ((im, g1), (yer, g1), (k4, g4)): q[m] = (30, 62, 84)
    for ad, q, kucuk in (('arazi', im, k4), ('yerel', yer, None)):
        k = Image.fromarray(q); Image.fromarray(kucuk).save(A / f'{ad}.webp', quality=84, method=5) if kucuk is not None else k.resize((1418, 945), Image.LANCZOS).save(A / f'{ad}.webp', quality=82, method=5)
        for i in range(6):
            for j in range(9): k.crop((j * 630, i * 630, j * 630 + 630, i * 630 + 630)).save(A / f'{ad}_{i}_{j}.webp', quality=80, method=5)

def gravite():
    """Bouguer gravitesi: EGM2008'in arazi yüzeyindeki serbest hava anomalisi eksi arazinin çekimi, 2670 kg/m³ (gravite_yuzey.py; 960 m aralıklı noktalar). Modelin ayrıntı
    sınırına (sigma 3,5 km) yumuşatılır; yoksa düzeltmedeki küçük arazi biçimleri benek olarak kalır. 23 Aralık 2026'ya kadar katman ilk çalışmanın ızgarasından
    (Asama2/sonuclar/gravity.npz) üretiliyordu; orada serbest hava deniz düzeyindeydi ve yüksek dağlarda sahte kütle fazlası kalıyordu. Arazi düzeltilmemiş alan yalnız dağları gösterir."""
    g = np.load(SONUC / 'gravite_yuzey.npz'); gx, gy = g['x'][0], g['y'][:, 0]; d = float(gx[1] - gx[0]); assert d > 0 and abs(gy[0] - gy[1] - d) < 1e-6
    w = gaussian_filter(g['faa_yuzey'].astype('float64') - 2670 * g['tc'], 3500 / d); m = (B[1] - B[0]) / 1418; xs, ys = np.meshgrid(B[0] + (np.arange(1418) + .5) * m, B[3] - (np.arange(945) + .5) * m)
    v = map_coordinates(w, [(gy[0] - ys) / d, (xs - gx[0]) / d], order=3).astype('float32'); q = np.clip((v + 130) / 70, 0, 1)      # -130 ... -60 mGal
    c = np.array([(38, 84, 140), (88, 142, 178), (150, 178, 184), (196, 192, 180), (204, 160, 124), (184, 100, 72), (138, 46, 40)]); lut = np.stack([np.interp(np.arange(256), np.linspace(0, 255, 7), k) for k in c.T], -1); t, _ = golge(dtm(120)[0], 120, 1.5)
    Image.fromarray(np.clip(lut[(q * 255).astype(np.uint8)] * np.clip(.5 + .42 * t, .5, 1.15)[..., None], 0, 255).astype(np.uint8)).save(A / 'gravite.webp', quality=84, method=5); print('Bouguer %1-99:', np.percentile(v, [1, 50, 99]).round(0))

def kodla(z, f):
    """Metre cinsinden yükseklik + 1000, iki bayt; mavi kanal geçerlilik."""
    ok = np.isfinite(z); q = (np.round(np.nan_to_num(z)) + 1000).clip(0, 65535).astype(np.uint16); Image.fromarray(np.dstack([q >> 8, q & 255, ok * 255]).astype(np.uint8)).save(f, 'WEBP', lossless=True, method=6, exact=True)

def pencere_yukseklik(O):
    s = Image.new('RGB', (11 * 96, 6 * 96))
    for i, o in enumerate(O):
        q = []
        for t in 'PC':
            z = np.load(VERI / 'dem' / f"{o[t]['k']}.npy"); z = np.where(su(z), np.nan, z); q.append(np.nanmean(z.reshape(252, 6, 252, 6), (1, 3)))
        kodla(np.hstack(q), A / f"h_{o['id']}.webp"); im = Image.open(VERI / f"goruntu/{o['P']['k']}_height.jpg"); r = min(756, max(190, o['D'] * 1.25 * 25)); x, y = (min(N - r, max(r, v)) for v in o['h'])
        s.paste(im.crop((int(x - r), int(y - r), int(x + r), int(y + r))).resize((96, 96), Image.LANCZOS), (i % 11 * 96, i // 11 * 96))
    s.save(A / 'kucuk.webp', quality=82, method=5)

def dunya(O, E):
    TD = {q['k']: q for q in E['TD']}; TC = {q['k']: q for q in E['TC']}
    for o in O:
        o['td'] = TD[o['P']['k']]['km'] if o['P']['k'] in TD else None; t = TC.get(o['C']['k']); o['cy'] = [t['yer'], t['km']] if t else None
    w = gpd.read_file('C:/Program Files/QGIS 4.2.3/apps/qgis/resources/data/world_map.gpkg', layer='countries'); w['geometry'] = w.geometry.simplify(.12); P = []
    for g in w.geometry:
        for p in getattr(g, 'geoms', [g]):
            if p.area > .25 and p.bounds[3] > -60: P.append([[round(a, 1), round(b, 1)] for a, b in p.exterior.coords])
    V = sorted({(round(f['geometry']['coordinates'][0], 1), round(f['geometry']['coordinates'][1], 1)) for d in ('Holocene', 'Pleistocene') for f in al(KK / f'data/GVP_{d}.geojson')['features'] if f['geometry']})
    sak(dict(saha=O, kara=P, volkan=V), 'dunya.json')

def bolge():
    s = (KK / 'Kapadokya_Atlas_Son/dist/Asama3/sonuclar/data.js').read_text('utf8'); e, _ = json.JSONDecoder().raw_decode(s[s.index('=') + 1:]); H = al(DV / 'harita.json')
    q = np.load(VERI / 'kapadokya_puan.npz'); c = q['c']; cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2; GX, GY = np.meshgrid(cx + (c - 2128) * 40, cy - (c - 2128) * 40); g = np.random.default_rng(5); depo = {}
    def bicim(x, y, D):
        """S2'nin aynı çapta bölgedeki rastgele yerler arasındaki yüzdelik sırası; 5 km altı sınanmadı."""
        if D < 5000: return None
        a = round(D / 500) * 500; r = (2 * YARICAP / a >= .5) & (2 * YARICAP / a <= 2); t = max(.4 * a, 5000)
        if a not in depo:
            M = np.nan_to_num(q['S2'][r], nan=-1).max(0); en = lambda u, v: M[np.hypot(GX - u, GY - v) <= t].max(); depo[a] = en, np.array([en(*v) for v in np.c_[g.uniform(B[0] + 8e3, B[1] - 8e3, 600), g.uniform(B[2] + 8e3, B[3] - 8e3, 600)]])
        en, bos = depo[a]; return round(100 * float(np.mean(bos < en(x, y))))
    # Opus 5.6 çizimleri, aynı yeri gösterenler bir arada
    K = al(SONUC / 'kapadokya_pencereler.json'); C = []
    for p in K:
        for kol in ('O', 'OA'):
            for k in son(Y, f"{kol}-{p['kod']}")['candidates']:
                x, a = (N - 1 - k['x'], -k['angle']) if kol == 'OA' else (k['x'], k['angle']); C.append(dict(x=p['x'] + (x - N / 2) * 40, y=p['y'] - (k['y'] - N / 2) * 40, a=k['major'] * 40, b=k['minor'] * 40, t=a, s=k['score'], f=k['form'], e=k['evidence'], g=k['against'], w=p['kod'] + kol))
    C.sort(key=lambda k: -k['s']); grup = []
    for k in C:
        D = np.sqrt(k['a'] * k['b'])
        for G in grup:
            d = G[0]; Dg = np.sqrt(d['a'] * d['b'])
            if np.hypot(k['x'] - d['x'], k['y'] - d['y']) < .4 * max(D, Dg) and .5 < D / Dg < 2: G.append(k); break
        else: grup.append([k])
    def bakis(x, y): return 2 * sum(min(N / 2 + (x - p['x']) / 40, N / 2 - (x - p['x']) / 40, N / 2 + (y - p['y']) / 40, N / 2 - (y - p["y"]) / 40) > 0 for p in K)
    OP = []
    for G in sorted(grup, key=lambda G: (-len({k['w'] for k in G}), -np.mean([k['s'] for k in G]))):
        d = G[0]; D = np.sqrt(d['a'] * d['b']); n = len({k['w'] for k in G})
        OP.append(dict(id=f'E{len(OP) + 1:02}', xy=X(d['x'], d['y']), D=round(D / 1000, 1), n=n, bak=max(n, bakis(d['x'], d['y'])), s=round(np.mean([k['s'] for k in G])), f=collections.Counter(k['f'] for k in G).most_common(1)[0][0], e=d['e'], g=d['g'], bic=bicim(d['x'], d['y'], D), c=[X(k['x'], k['y']) + [round(k['a'] / 1000, 1), round(k['b'] / 1000, 1), round(k['t']), k['s']] for k in G]))
    yakin = lambda x, y, D, S: min(((np.hypot(x - B[0] - s['xy'][0] * 1000, B[3] - y - s['xy'][1] * 1000), s) for s in S), key=lambda t: t[0])
    ob = e['obs']; ob = {o['uid']: o for o in ob} if isinstance(ob, list) else ob; ES = []
    kume = [r for r in e['groups'] if r['repeat'] and r['arm'] in 'WT'] + [r for r in e['old'] if r['priority'] in ('A', 'K1', 'K2')]
    for r in kume:
        o = ob.get(r.get('uid')) or {}; d, s = yakin(r['x'], r['y'], r['D'], OP); eq = d < max(.4 * r['D'], 2000) and .5 < s['D'] * 1000 / r['D'] < 2
        ES.append(dict(id=r['code'], ad=r['town'], xy=X(r['x'], r['y']), D=round(r['D'] / 1000, 1), a=round(r['a'] / 1000, 1), b=round(r['b'] / 1000, 1), t=round(r['theta']), n=r.get('n', r.get('primary')), sc=r['scales'], gr=r.get('grade', r.get('best')), bic=bicim(r['x'], r['y'], r['D']), op=s['id'] if eq else None, ek=[k for k in (o.get('support'), o.get('against'), o.get('alternative')) if k], on=r.get('priority')))
    R = []; T = collections.defaultdict(list)
    for k, o in KIM.items():
        if o['tur'] == 'rastgele' and son(YK, 'D-' + k): T[o['ad']].append((son(YK, 'D-' + k)['window_score'], o))
    for ad, v in T.items(): o = v[0][1]; R.append(dict(ad=ad, xy=X(o['hx'], o['hy']), D=o['D'] / 1000, dk=[t[0] for t in v], bic=bicim(o['hx'], o['hy'], o['D'])))
    for o in H['oneri']: o['bic'] = bicim(B[0] + o['xy'][0] * 1000, B[3] - o['xy'][1] * 1000, o['D'] * 1000); o['not'] = H['not'][o['ad']]
    sinir = [dict(ad=r['name'], p=[X(*p) for p in r['points']]) for r in e['ref']]; kasaba = [[t['name'], *X(t['x'], t['y'])] for t in e['towns'] if t['name'] not in ('Kocasinan', 'Melikgazi')]
    sak(dict(en=H['en'], boy=H['boy'], oneri=H['oneri'], opus=OP, eski=ES, rast=R, rastgele=H['rastgele'], sinir=sinir, kasaba=kasaba, dag=H['vol'], eksen=H['eksen'], mp1=H['mp1'], mp2=H['mp2'], kaynak=H['kaynak']), 'bolge.json')
    print('öneri', len(H['oneri']), 'opus yeri', len(OP), 'çizim', len(C), 'eski', len(ES), 'rastgele', len(R)); print([(o['id'], o['n'], o['bak'], o['s'], o['D'], o['bic']) for o in OP][:12]); print(sorted(((o['bic'] or 0, o['id'], o['ad'], o['op']) for o in ES), reverse=True)[:14]); print([(o['ad'], o['bic'], round(np.mean(o['dk']))) for o in H['oneri']]); print([(r['ad'], r['bic'], round(np.mean(r['dk']))) for r in R])

if __name__ == '__main__':
    O = al(DV / 'oyun.json'); E = al(DV / 'ezber.json')
    if 'gravite' in sys.argv: gravite(); sys.exit()
    if 'kayit' not in sys.argv: karolar(); gravite(); kodla(dtm(120)[0], A / 'h_bolge.webp'); pencere_yukseklik(O)
    dunya(O, E); bolge()
    f = list(A.iterdir()); print(len(f), 'dosya', sum(k.stat().st_size for k in f) // 10**5 / 10, 'MB', {k.name: k.stat().st_size // 1000 for k in DV.iterdir()}, {k: (A / k).stat().st_size // 1000 for k in ('arazi.webp', 'yerel.webp', 'gravite.webp', 'h_bolge.webp', 'kucuk.webp')})
