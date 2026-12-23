"""Yineleme örneklemi: kullanılmamış kalderalar, her birine bir arazi kontrolü (C) ve bir kalderasız yanardağ (V); üçü de kimliksiz pencere.

  python yineleme.py sec        sahaları ve kontrolleri seçer      -> sonuc/yineleme_saha.json
  python yineleme.py pencere    180 kadar kimliksiz pencereyi çizer -> sonuc/yineleme_pencere.json, veri/yineleme/

Kurallar PROTOKOL_YINELEME.md içindedir. Yaşlı sahaların merkezleri sonuc/yineleme_yasli.csv dosyasından okunur (kaynaklarıyla)."""
import concurrent.futures, random, sys
import pandas as pd
import kimliksiz
from ortak import *
from sahalar import GVP, engebe, katalog, uzaklik

TOHUM = 20261223
GENC_N, ARALIK = 30, 30.                     # genç saha sayısı, kullanılmış ve seçilmiş kalderalara en az uzaklık (km)
DUZ = ('Stratovolcano', 'Stratovolcano(es)', 'Shield', 'Shield(s)', 'Complex', 'Compound', 'Lava dome', 'Lava dome(s)')
KLASOR = VERI / 'yineleme'


def genislik(D, g): return float(np.clip(3.2 * D * 1000 * g.uniform(.8, 1.25), 24000, 100000))


def olc(epsg, x, y, w):
    """Hedef merkezli w genişliğinde pencerenin boşluk payı ve engebesi (240 m)."""
    z = oku(epsg, x, y, w, round(w / 240), 3)
    return float(su(z).mean()), engebe(z)


def havuz():
    d = katalog(); eski = al(SONUC / 'sahalar.json'); g = np.random.default_rng(TOHUM)
    tr = d.lat.between(36, 42) & d.lon.between(27.2, 45)
    q = d[d.D.between(5, 45) & d.lat.notna() & (d.ma < 2.6) & ~d.kaba & ~tr]
    genc = [dict(ad=r.CALDERA.strip(), lat=r.lat, lon=r.lon, D=float(r.D), ma=float(r.ma), kaynak='CCDB') for r in q.itertuples()]
    y = pd.read_csv(SONUC / 'yineleme_yasli.csv', encoding='utf-8-sig'); y = y[y.karar == 'al']
    yasli = [dict(ad=r.ad, lat=r.lat, lon=r.lon, D=float(np.sqrt(r.Dmax * r.Dmin)), ma=float(r.ma), kaynak=r.liste) for r in y.itertuples()]
    tut = []
    for grup, L in (('yasli', yasli), ('genc', [genc[i] for i in g.permutation(len(genc))])):
        for r in L:
            if all(uzaklik(r['lon'], r['lat'], t['lon'], t['lat']) > ARALIK for t in eski + tut): tut.append(dict(r, grup=grup))
    return d, tut


def yasakli(d):
    y = pd.read_csv(SONUC / 'yineleme_yasli.csv', encoding='utf-8-sig').dropna(subset=['lat', 'lon'])
    kal = [f['geometry']['coordinates'][:2] for p in GVP for f in al(p)['features'] if f['geometry'] and 'aldera' in json.dumps(f['properties'])]
    return np.array([[a, b] for a, b in zip(d.lon, d.lat) if np.isfinite(a + b)] + kal + list(map(list, zip(y.lon, y.lat))))


def esle(t):
    """Bir sahanın penceresini ölçer; engebesi en yakın kalderasız araziyi (70-220 km) ve kalderasız yanardağı bulur."""
    i, r, yasak, dag = t; f = KLASOR / 'eslesme' / f'Y{i:03}.json'
    if f.exists(): return al(f)
    g = np.random.default_rng(TOHUM + i); w = genislik(r['D'], g); epsg = utm(r['lon'], r['lat']); x, y = cevir(4326, epsg).transform(r['lon'], r['lat'])
    e, h = olc(epsg, x, y, w); o = dict(id=f'Y{i:03}', w=w, epsg=epsg, x=x, y=y, eksik=e, engebe=[float(v) for v in h], **r)
    fark = lambda v: float(abs(v[0] - h[0]) + abs(v[1] - h[1]))
    uygun = lambda yx, yy, cx, cy: not np.any((abs(yx - cx) < w / 2 + 5000) & (abs(yy - cy) < w / 2 + 5000))
    if e <= .2:
        G, H = 240, 220000 + w / 2 + 2000; n = int(2 * H // G); z = oku(epsg, x, y, n * G, n, 3); m = su(z); k = round(w / 2 / G); H = n * G / 2
        yx, yy = cevir(4326, epsg).transform(yasak[:, 0], yasak[:, 1]); ad = []
        for _ in range(3000):
            a, u = g.uniform(0, 2 * np.pi), g.uniform(70e3, 220e3); cx, cy = x + u * np.sin(a), y + u * np.cos(a)
            if not uygun(yx, yy, cx, cy): continue
            j, s = int((cx - x + H) / G), int((y + H - cy) / G); sl = np.s_[s - k:s + k, j - k:j + k]; q = float(m[sl].mean())
            if q > min(.2, e + .05): continue
            v = engebe(z[sl])
            if np.isfinite(v).all(): ad.append((fark(v), cx, cy, q))
            if len(ad) >= 250: break
        if len(ad) >= 20: u, cx, cy, q = min(ad); o['C'] = dict(epsg=epsg, x=cx, y=cy, eksik=q, fark=u, havuz=len(ad))
        ad = []
        for s in g.permutation(len(dag))[:60]:
            v = dag[s]; ep = utm(v['lon'], v['lat']); cx, cy = cevir(4326, ep).transform(v['lon'], v['lat'])
            yakin = yasak[uzaklik(v['lon'], v['lat'], yasak[:, 0], yasak[:, 1]) < 250]; yx, yy = cevir(4326, ep).transform(yakin[:, 0], yakin[:, 1]) if len(yakin) else (np.zeros(0), np.zeros(0))
            if not uygun(yx, yy, cx, cy): continue
            q, b = olc(ep, cx, cy, w)
            if q <= .2 and np.isfinite(b).all(): ad.append((fark(b), cx, cy, q, ep, v['ad']))
        o['V'] = [dict(epsg=a[4], x=a[1], y=a[2], eksik=a[3], fark=a[0], ad=a[5]) for a in sorted(ad)[:8]]
    yaz(f, o); print(o['id'], r['ad'], r['grup'], f"eksik {e:.2f} C {o.get('C', {}).get('fark', '-')} V {len(o.get('V', []))}", flush=True); return o


def sec():
    d, L = havuz(); yasak = yasakli(d); print('havuz', pd.Series([r['grup'] for r in L]).value_counts().to_dict(), '| yasak merkez', len(yasak))
    dag = [dict(ad=f['properties']['Volcano_Name'], lon=f['geometry']['coordinates'][0], lat=f['geometry']['coordinates'][1]) for p in GVP for f in al(p)['features']
           if f['geometry'] and f['properties']['Primary_Volcano_Type'] in DUZ and 'aldera' not in json.dumps(f['properties'])]
    print('kalderasız yanardağ', len(dag))
    with concurrent.futures.ThreadPoolExecutor(8) as ex: S = list(ex.map(esle, [(i + 1, r, yasak, dag) for i, r in enumerate(L)]))
    son, dolu, say = [], set(), 0
    for o in S:                                                                     # genç sahalar rastgele sırada; ilk 30 tam üçlü alınır
        v = next((a for a in o.get('V', []) if a['ad'] not in dolu), None)
        if 'C' not in o or v is None or (o['grup'] == 'genc' and say >= GENC_N): continue
        dolu.add(v['ad']); say += o['grup'] == 'genc'; son.append(dict(o, V=v))
    yaz(SONUC / 'yineleme_saha.json', son); print('üçlü', pd.Series([o['grup'] for o in son]).value_counts().to_dict(), '| düşen yaşlı', [o['ad'] for o in S if o['grup'] == 'yasli' and o['id'] not in {q['id'] for q in son}])


def pencere():
    g = np.random.default_rng(TOHUM + 9000); out = []
    for o in al(SONUC / 'yineleme_saha.json'):
        for tur in 'PCV':
            c = o if tur == 'P' else o[tur]; r, t = .18 * o['w'] * np.sqrt(g.random()), g.uniform(0, 2 * np.pi)
            out.append(dict(saha=o['id'], tur=tur, grup=o['grup'], ma=o['ma'], ad=c['ad'] if tur == 'V' else o['ad'], kaynak=o['kaynak'], epsg=c['epsg'], hx=c['x'], hy=c['y'], D=o['D'] * 1000, w=o['w'],
                            x=c['x'] + r * np.cos(t), y=c['y'] + r * np.sin(t), aci=float(g.uniform(0, 360)), ayna=bool(g.random() < .5)))
    random.Random(TOHUM).shuffle(out)
    for i, o in enumerate(out): o['kod'] = f'Y{i + 1:03}'
    kimliksiz.GOR = KLASOR / 'goruntu'                                              # çizim, ilk kimliksiz kolun aynısı
    with concurrent.futures.ThreadPoolExecutor(8) as ex: list(ex.map(kimliksiz.yap, out))
    yaz(SONUC / 'yineleme_pencere.json', out); print(len(out), 'pencere; boşluk en çok', sorted(((o['bos'], o['kod'], o['tur'], o['ad']) for o in out), reverse=True)[:6])


if __name__ == '__main__': dict(sec=sec, pencere=pencere)[sys.argv[1]]()
