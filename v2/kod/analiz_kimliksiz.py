"""Ek 4 kollarının çözümlemesi; ilk kimliksiz yanıttan önce yazıldı. Çıktılar sonuc/opus_kimliksiz/."""
import json, numpy as np, pandas as pd
from pyproj import Transformer
from scipy.stats import binomtest
import opus
from analiz_opus import GR, auc, bs
V2 = opus.V2; CIK = V2 / 'sonuc/opus_kimliksiz'; N = opus.N
al = lambda f: json.loads(f.read_text('utf8')); YK = {f.stem: al(f)['sonuc'] for f in (CIK / 'yanit').glob('*.json')}; YO = {k: y['sonuc'] for k, y in opus.yanitlar().items()}
P = {o['kod']: o for o in al(V2 / 'sonuc/pencereler.json')}; D = {o['kod']: o for o in al(V2 / 'sonuc/kimliksiz.json')}
def km(o, s):
    lo, la = Transformer.from_crs(o['epsg'], 4326, always_xy=True).transform(o['x'], o['y']); a, b, c, d = np.radians([la, s['latitude'], lo, s['longitude']])
    return 12742 * np.arcsin(np.sqrt(np.sin((b - a) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin((d - c) / 2) ** 2))
def isabet(o, s):
    m = o['w'] / N; return any(np.hypot(c['x'] - o['px'], c['y'] - o['py']) * m <= .4 * o['D'] and .5 <= np.sqrt(c['major'] * c['minor']) * m / o['D'] <= 2 for c in s['candidates'])
r = []
for k, o in P.items():
    d, t = YK.get('D-' + k), YK.get('TD-' + k); to = YO.get('T-' + k) or YK.get('TC-' + k)
    r.append(dict(saha=o['saha'], kod=k, ad=o['ad'], tur=o['tur'], grup=o['grup'], ma=o['ma'], ozgun=(YO.get('O-' + k) or {}).get('window_score'), kimliksiz=d and d['window_score'], isabet=d and isabet(D[k], d), genislik_km=round(D[k]['w'] / 1e3, 1),
                  ozgun_hata_km=to and round(km(o, to), 1), kimliksiz_hata_km=t and round(km(D[k], t), 1), kimliksiz_yer=t and t['place'], guven=t and t['confidence']))
d = pd.DataFrame(r); d.to_csv(CIK / 'puan.csv', index=False, encoding='utf-8-sig')
for kol, L in (('T özgün kalderalı', [km(P[k], YO['T-' + k]) for k in P if YO.get('T-' + k)]), ('TA ayna', [km(P[k], YK['TA-' + k]) for k in P if YK.get('TA-' + k)]), ('TC özgün kontrol', [km(P[k], YK['TC-' + k]) for k in P if YK.get('TC-' + k)]),
               ('TD kimliksiz kalderalı', d[d.tur == 'P'].kimliksiz_hata_km.dropna()), ('TD kimliksiz kontrol', d[d.tur == 'C'].kimliksiz_hata_km.dropna())):
    L = np.array(L, float); print(f'{kol:24} n={len(L)} tanınan (<=150 km) {(L <= 150).sum()} ortanca {np.median(L):.1f} km')
w = d.pivot(index='saha', columns='tur', values=['ozgun', 'kimliksiz', 'isabet', 'kimliksiz_hata_km']); m = d[d.tur == 'P'].set_index('saha').loc[w.index]; out = []
tan = (w['kimliksiz_hata_km'] <= 150).any(axis=1)
for ad, sec in (('bütün çiftler', tan | ~tan), ('kimliksizde tanınmayan', ~tan), ('kimliksizde tanınan', tan)):
    for g, G in GR.items():
        for kol in ('ozgun', 'kimliksiz'):
            q = w[sec & m.grup.isin(G)][[(kol, 'P'), (kol, 'C')] + [('isabet', 'P'), ('isabet', 'C')]].dropna(subset=[(kol, 'P'), (kol, 'C')])
            if len(q) < 3: continue
            p, c = q[(kol, 'P')].values.astype(float), q[(kol, 'C')].values.astype(float); v = np.where(p > c, 1, np.where(p == c, .5, 0)); a, b = bs(len(q), lambda i: auc(p[i], c[i])), bs(len(q), lambda i: v[i].mean())
            s = dict(kume=ad, grup=g, kol=kol, n=len(q), auc=auc(p, c), auc_alt=a[0], auc_ust=a[1], cift=v.mean(), cift_alt=b[0], cift_ust=b[1], p=binomtest(int(v.sum()), len(v)).pvalue)
            if kol == 'kimliksiz': s.update(isabet=q[('isabet', 'P')].astype(float).mean(), sans=q[('isabet', 'C')].astype(float).mean())
            out.append(s)
o = pd.DataFrame(out).round(3); o.to_csv(CIK / 'ozet.csv', index=False, encoding='utf-8-sig'); print(o.to_string(index=False))
z = pd.DataFrame([dict(ad=q['ad'], tur=q['tur'], puan=YK['D-' + k]['window_score'], isabet=isabet(q, YK['D-' + k]), tanindi=bool(YK.get('TD-' + k)) and km(q, YK['TD-' + k]) <= 150, yer=(YK.get('TD-' + k) or {}).get('place')) for k, q in D.items() if q['grup'] == 'Z' and YK.get('D-' + k)])
if len(z):
    z.to_csv(CIK / 'kapadokya.csv', index=False, encoding='utf-8-sig'); print('Kapadokya görünümü', len(z), 'tanınan', int(z.tanindi.sum()))
    for kume, q in (('hepsi', z), ('tanınmayan', z[~z.tanindi])):
        g = q.groupby(['tur', 'ad']).agg(n=('puan', 'size'), puan=('puan', 'mean'), isabet=('isabet', 'mean')).reset_index(); b = g[g.tur == 'rastgele']
        for kol in ('puan', 'isabet'): g['p_' + kol] = [(np.sum(b[kol] >= v) + 1) / (len(b) + 1) for v in g[kol]]
        print(kume); print(g.round(2).to_string(index=False))
