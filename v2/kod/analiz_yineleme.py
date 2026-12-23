"""Yinelemenin çözümlemesi; ilk yineleme yanıtından önce yazıldı. Çıktılar sonuc/opus_yineleme/ (puan.csv, ozet.csv)."""
import json, numpy as np, pandas as pd
from pyproj import Transformer
from scipy.stats import binomtest
import opus
from analiz_opus import auc, bs
V2 = opus.V2; CIK = V2 / 'sonuc/opus_yineleme'; N = opus.N; al = lambda f: json.loads(f.read_text('utf8'))
Y = {f.stem: al(f)['sonuc'] for f in (CIK / 'yanit').glob('*.json')}; L = al(V2 / 'sonuc/yineleme_pencere.json')
def km(o, s):
    lo, la = Transformer.from_crs(o['epsg'], 4326, always_xy=True).transform(o['x'], o['y']); a, b, c, d = np.radians([la, s['latitude'], lo, s['longitude']])
    return 12742 * np.arcsin(np.sqrt(np.sin((b - a) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin((d - c) / 2) ** 2))
def isabet(o, s):
    m = o['w'] / N; return any(np.hypot(c['x'] - o['px'], c['y'] - o['py']) * m <= .4 * o['D'] and .5 <= np.sqrt(c['major'] * c['minor']) * m / o['D'] <= 2 for c in s['candidates'])
r = [dict(saha=o['saha'], tur=o['tur'], grup=o['grup'], ma=o['ma'], ad=o['ad'], kaynak=o['kaynak'], kod=o['kod'], puan=(d := Y.get('D-' + o['kod'])) and d['window_score'], isabet=d and isabet(o, d),
          hata_km=(t := Y.get('TD-' + o['kod'])) and round(km(o, t), 1), yer=t and t['place'], guven=t and t['confidence']) for o in L]
d = pd.DataFrame(r); d.to_csv(CIK / 'puan.csv', index=False, encoding='utf-8-sig'); print('eksik puan', int(d.puan.isna().sum()), 'eksik yer', int(d.hata_km.isna().sum()))
for g, q in d.groupby(['grup', 'tur']): print(g, f"n={len(q)} puan ortanca {q.puan.median():.0f}, tanınan {int((q.hata_km <= 150).sum())}, isabet {q.isabet.astype(float).mean():.2f}")
w = d.pivot(index='saha', columns='tur', values=['puan', 'hata_km', 'isabet']); m = d[d.tur == 'P'].set_index('saha').loc[w.index]; out = []
def satir(kume, grup, kiyas, p, c, **k):
    p, c = np.array(p, float), np.array(c, float); s = ~(np.isnan(p) | np.isnan(c)); p, c = p[s], c[s]
    if len(p) < 5: return
    v = np.where(p > c, 1, np.where(p == c, .5, 0)); a, b = bs(len(p), lambda i: auc(p[i], c[i])), bs(len(p), lambda i: v[i].mean())
    out.append(dict(kume=kume, grup=grup, kiyas=kiyas, n=len(p), auc=auc(p, c), auc_alt=a[0], auc_ust=a[1], cift=v.mean(), cift_alt=b[0], cift_ust=b[1], p=binomtest(int(v.sum()), len(v)).pvalue, **k))
for g in ('genc', 'yasli'):
    for kiyas in 'CV':
        q, h = w[m.grup == g], m[m.grup == g]; tan = (q[[('hata_km', 'P'), ('hata_km', kiyas)]] <= 150)
        for kume, sec in (('yeni', tan.iloc[:, 0] | True), ('yeni, ikisi de tanınmayan', ~tan.any(axis=1)), ('yeni, kaldera tanınmayan', ~tan.iloc[:, 0]), ('yeni, yalnız CCDB', h.kaynak.values == 'CCDB'), ('yeni, yalnız ek liste', h.kaynak.values != 'CCDB')):
            satir(kume, g, kiyas, q[sec][('puan', 'P')], q[sec][('puan', kiyas)])
e = pd.read_csv(V2 / 'sonuc/opus_kimliksiz/puan.csv').pivot(index='saha', columns='tur', values=['kimliksiz', 'kimliksiz_hata_km']); em = pd.read_csv(V2 / 'sonuc/opus_kimliksiz/puan.csv').query("tur=='P'").set_index('saha').loc[e.index]
for g, G in (('genc', ['G1', 'G2']), ('yasli', ['G3', 'G4'])):
    a, b = e[em.grup.isin(G)], w[m.grup == g]; satir('ilk', g, 'C', a[('kimliksiz', 'P')], a[('kimliksiz', 'C')]); f = lambda t: np.r_[a[('kimliksiz', t)].astype(float), b[('puan', t)].astype(float)]; satir('ilk + yeni', g, 'C', f('P'), f('C'))
    ta, tb = (a['kimliksiz_hata_km'] <= 150).any(axis=1), (b['hata_km'][['P', 'C']] <= 150).any(axis=1); f = lambda t: np.r_[a[~ta][('kimliksiz', t)].astype(float), b[~tb][('puan', t)].astype(float)]; satir('ilk + yeni, ikisi de tanınmayan', g, 'C', f('P'), f('C'))
o = pd.DataFrame(out).round(3); o.to_csv(CIK / 'ozet.csv', index=False, encoding='utf-8-sig'); print(o.to_string(index=False))
