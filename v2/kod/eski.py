"""Eski kaldera (P) ile eski, kalderasız yanardağ (E) çiftleri; her yer üç kimliksiz görünümde.

  python eski.py sec        yanardağları engebe, yaş ve büyüklüğe göre kalderalarla eşler -> sonuc/eski_saha.json
  python eski.py pencere    kimliksiz pencereleri çizer                        -> sonuc/eski_pencere.json, veri/eski/

Kurallar PROTOKOL_ESKI.md içindedir. Kalderalar ilk iki turun 2,6 Ma'dan yaşlı sahalarıdır; yanardağlar sonuc/eski_yanardag.csv dosyasından okunur (kaynaklarıyla)."""
import concurrent.futures, random, sys
import pandas as pd
from scipy.optimize import linear_sum_assignment
import kimliksiz
from ortak import *
from sahalar import engebe, katalog, uzaklik
from yineleme import yasakli

TOHUM, GOR, YAS, BOY = 20261224, 3, .5, .5    # tohum, görünüm sayısı; yaş ve büyüklük farkının eşleştirmedeki ağırlıkları
KLASOR = VERI / 'eski'; OLMAZ = 1e3; YAKIN = 25


def kalderalar():
    out = []
    for f, G in (('kimliksiz.json', ('G3', 'G4')), ('yineleme_pencere.json', ('yasli',))):
        out += [dict(saha=o['saha'], ad=o['ad'], ma=o['ma'], D=o['D'], w=o['w'], epsg=o['epsg'], x=o['hx'], y=o['hy']) for o in al(SONUC / f) if o['tur'] == 'P' and o['grup'] in G]
    return out


def yanardaglar(): return pd.read_csv(SONUC / 'eski_yanardag.csv', encoding='utf-8-sig')


def merkezler():
    """Bilinen ve önerilmiş bütün kaldera merkezleri (boylam, enlem)."""
    y = yanardaglar(); y = y[(y.karar == 'alma') & (y.kaldera == 'var')].dropna(subset=['lat', 'lon'])
    return np.vstack([yasakli(katalog()), y[['lon', 'lat']].values.astype(float)])


def olc(o, W=None):
    """Merkezli pencerelerin boşluk payı ve engebesi (240 m). W verilirse tek okumadan her genişlik için ayrı ölçer."""
    G = 240; n = 2 * round(max(W or [o['w']]) / 2 / G) + 2; z = oku(o['epsg'], o['x'], o['y'], n * G, n, 3); m = su(z); out = []
    for w in W or [o['w']]:
        k = round(w / 2 / G); s = np.s_[n // 2 - k:n // 2 + k, n // 2 - k:n // 2 + k]; out.append((float(m[s].mean()), *map(float, engebe(z[s]))))
    return out if W else out[0]


def cap(o):
    """Yanardağın araziden ölçülen çapı (m): merkez çevresindeki ortanca yükseklik profilinin, 2 km içindeki doruktan 25 km içindeki en alçak halkaya inişin %75'ini tamamladığı yarıçapın iki katı."""
    G, n = 200, 250; z = oku(o['epsg'], o['x'], o['y'], n * G, n, 3); z = np.where(su(z), np.nan, z); y, x = np.mgrid[:n, :n]; R = np.hypot(x - n / 2 + .5, y - n / 2 + .5) * G
    p = np.array([np.nanmedian(z[(R >= a) & (R < a + 500)]) for a in range(0, 25000, 500)]); t = np.nanmax(z[R < 2000]); i = int(np.nanargmin(p)); q = np.flatnonzero(p[:i + 1] <= t - .75 * (t - p[i])); return 2. * (q[0] * 500 + 250)


def yakin(o, M, r):
    """o merkezli UTM düzleminde, r metreden yakın kaldera merkezleri."""
    lo, la = cevir(o['epsg'], 4326).transform(o['x'], o['y']); q = M[uzaklik(lo, la, M[:, 0], M[:, 1]) < r / 1000]
    return np.c_[cevir(4326, o['epsg']).transform(q[:, 0], q[:, 1])] - [o['x'], o['y']] if len(q) else np.zeros((0, 2))


def dondur(q, a): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return q @ np.array([[c, -s], [s, c]]).T      # cv2 ile aynı yön (saat yönünün tersi)


def sec():
    P, M = kalderalar(), merkezler(); y = yanardaglar(); y = y[y.karar == 'al']; E = []
    for r in y.itertuples():
        ep = utm(r.lon, r.lat); a, b = cevir(4326, ep).transform(r.lon, r.lat); E.append(dict(ad=r.ad, ma=float(np.sqrt(r.ma_min * r.ma_max)), epsg=ep, x=a, y=b, oyuk=bool(r.kaldera == 'oyuk')))
    W = [o['w'] for o in P]
    with concurrent.futures.ThreadPoolExecutor(8) as ex: hp, he, H = list(ex.map(olc, P)), list(ex.map(lambda o: olc(o, W), E)), np.array(list(ex.map(cap, E)))
    yer = y[['lon', 'lat']].values.astype(float); al_ = []                             # YAKIN km'den yakın yapılardan ölçülen çapı büyük olan kalır
    for j in np.argsort(-H, kind='stable'):
        if all(uzaklik(*yer[j], *yer[k]) >= YAKIN for k in al_): al_.append(int(j))
        else: print('yakın yapı nedeniyle çıktı:', E[j]['ad'])
    F, Y = np.zeros((len(P), len(E))), np.zeros((len(P), len(E))); C = np.full_like(F, OLMAZ)
    for j, e in enumerate(E):
        if j not in al_: continue
        d = yakin(e, M, 90000)
        for i, p in enumerate(P):
            b, u, v = he[j][i]; F[i, j] = abs(u - hp[i][1]) + abs(v - hp[i][2]); Y[i, j] = abs(np.log(e['ma'] / p['ma']))
            if b <= .2 and np.isfinite(F[i, j]) and not np.any(np.abs(d).max(axis=1) < p['w'] / 2 + 5000): C[i, j] = F[i, j] + YAS * Y[i, j] + BOY * abs(np.log(H[j] / p['D']))
    I, J = linear_sum_assignment(C); son = []
    for i, j in zip(I, J):
        if C[i, j] < OLMAZ: son.append(dict(id=P[i]['saha'], w=P[i]['w'], D=P[i]['D'], P=P[i], E=dict(E[j], eksik=he[j][i][0], fark=float(F[i, j]), yas_orani=float(np.exp(Y[i, j])), cap=float(H[j]), cap_orani=float(H[j] / P[i]['D']))))
    yaz(SONUC / 'eski_saha.json', son); dolu = {s['E']['ad'] for s in son}
    print(len(P), 'kaldera,', len(E), 'yanardağ,', len(son), 'çift; eşlenemeyen yanardağ', [e['ad'] for e in E if e['ad'] not in dolu])
    for s in son: print(f"{s['id']} {s['P']['ad'][:22]:22} {s['P']['ma']:5.1f} | {s['E']['ad'][:26]:26} {s['E']['ma']:5.1f}  w {s['w'] / 1000:.0f} km  engebe farkı {s['E']['fark']:.2f}  yaş oranı {s['E']['yas_orani']:.1f}  çap {s['E']['cap'] / 1000:.0f}/{s['D'] / 1000:.0f} km")
    f = lambda k: np.median([s['E'][k] for s in son]); print(f"ortanca engebe farkı {f('fark'):.2f}, yaş oranı {f('yas_orani'):.2f}, çap oranı {f('cap_orani'):.2f}; yaş ortancası kaldera {np.median([s['P']['ma'] for s in son]):.1f}, yanardağ {f('ma'):.1f}")


def pencere():
    g = np.random.default_rng(TOHUM); M = merkezler(); out = []
    for s in al(SONUC / 'eski_saha.json'):
        for tur in 'PE':
            c = s[tur]; w = s['w']; d = yakin(c, M, 120000) if tur == 'E' else np.zeros((0, 2))
            for v in range(GOR):
                for _ in range(500):                                                  # yanardağ penceresine bilinen kaldera merkezi düşerse yeniden çekilir
                    r, t, a = .18 * w * np.sqrt(g.random()), g.uniform(0, 2 * np.pi), float(g.uniform(0, 360)); dx, dy = r * np.cos(t), r * np.sin(t)
                    if not np.any(np.abs(dondur(d - [dx, dy], a)).max(axis=1) < w / 2): break
                else: raise RuntimeError('temiz pencere yok ' + c['ad'])
                out.append(dict(saha=s['id'], tur=tur, gor=v + 1, ma=c['ma'], ad=c['ad'], epsg=c['epsg'], hx=c['x'], hy=c['y'], D=s['D'], w=w, x=c['x'] + dx, y=c['y'] + dy, aci=a, ayna=bool(g.random() < .5)))
    random.Random(TOHUM).shuffle(out)
    for i, o in enumerate(out): o['kod'] = f'E{i + 1:03}'
    kimliksiz.GOR = KLASOR / 'goruntu'                                              # çizim, önceki kimliksiz kolların aynısı
    with concurrent.futures.ThreadPoolExecutor(8) as ex: list(ex.map(kimliksiz.yap, out))
    yaz(SONUC / 'eski_pencere.json', out); print(len(out), 'pencere; boşluk en çok', sorted(((o['bos'], o['kod'], o['tur'], o['ad']) for o in out), reverse=True)[:8])


if __name__ == '__main__': dict(sec=sec, pencere=pencere)[sys.argv[1]]()
