"""Eski kaldera / eski yanardağ çözümlemesi; ilk çağrıdan önce yazıldı. Çıktılar sonuc/opus_eski/ (puan.csv, cift.csv, ozet.csv).
`--sahte` yanıt olmadan, uydurma puanlarla uçtan uca sınar ve hiçbir şey yazmaz."""
import json, sys, numpy as np, pandas as pd
from pyproj import Transformer
from scipy.stats import binomtest
import opus
from analiz_opus import auc, bs
V2 = opus.V2; CIK = V2 / 'sonuc/opus_eski'; N = opus.N; SAHTE = '--sahte' in sys.argv; al = lambda f: json.loads(f.read_text('utf8'))
L = al(V2 / 'sonuc/eski_pencere.json'); S = {s['id']: s for s in al(V2 / 'sonuc/eski_saha.json')}
if SAHTE:
    g = np.random.default_rng(5); Y = {'D-' + o['kod']: dict(window_score=int(np.clip(g.normal(55 if o['tur'] == 'P' else 35, 22), 0, 100)), candidates=[dict(x=o['px'], y=o['py'], major=o['D'] / o['w'] * N, minor=o['D'] / o['w'] * N)]) for o in L}
    Y |= {'TD-' + o['kod']: dict(latitude=float(g.uniform(-60, 60)), longitude=float(g.uniform(-180, 180)), place='?', confidence=5) for o in L if o['gor'] == 1}; Y['D-' + L[0]['kod']] = None
else: Y = {f.stem: al(f)['sonuc'] for f in (CIK / 'yanit').glob('*.json')}
def km(o, s):
    lo, la = Transformer.from_crs(o['epsg'], 4326, always_xy=True).transform(o['x'], o['y']); a, b, c, d = np.radians([la, s['latitude'], lo, s['longitude']])
    return 12742 * np.arcsin(np.sqrt(np.sin((b - a) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin((d - c) / 2) ** 2))
def isabet(o, s):
    m = o['w'] / N; return any(np.hypot(c['x'] - o['px'], c['y'] - o['py']) * m <= .4 * o['D'] and .5 <= np.sqrt(c['major'] * c['minor']) * m / o['D'] <= 2 for c in s['candidates'])
r = []
for o in L:
    d, t = Y.get('D-' + o['kod']), Y.get('TD-' + o['kod'])
    r.append(dict(saha=o['saha'], tur=o['tur'], gor=o['gor'], ma=o['ma'], ad=o['ad'], kod=o['kod'], puan=d['window_score'] if d else np.nan, isabet=float(isabet(o, d)) if d else np.nan, cizim=len(d['candidates']) if d else np.nan,
                  hata_km=round(km(o, t), 1) if t else np.nan, yer=t and t['place'], guven=t and t['confidence']))
d = pd.DataFrame(r); print('eksik puan', int(d.puan.isna().sum()), '| eksik yer', int(d[d.gor == 1].hata_km.isna().sum()))
q = d.groupby(['saha', 'tur']).agg(puan=('puan', 'mean'), hata=('hata_km', 'first'), isabet=('isabet', 'mean'), ss=('puan', 'std')).unstack(); ilk = d[d.gor == 1].pivot(index='saha', columns='tur', values='puan').loc[q.index]
e = pd.DataFrame(dict(kaldera=[S[i]['P']['ad'] for i in q.index], kaldera_ma=[S[i]['P']['ma'] for i in q.index], yanardag=[S[i]['E']['ad'] for i in q.index], yanardag_ma=[S[i]['E']['ma'] for i in q.index],
                      oyuk=[S[i]['E']['oyuk'] for i in q.index], fark=[S[i]['E']['fark'] for i in q.index], yas_orani=[S[i]['E']['yas_orani'] for i in q.index], cap_orani=[S[i]['E']['cap_orani'] for i in q.index]), index=q.index)
for t in 'PE': e['puan_' + t], e['ilk_' + t], e['tan_' + t], e['isabet_' + t] = q[('puan', t)], ilk[t], q[('hata', t)] <= 150, q[('isabet', t)]
C = pd.concat([pd.read_csv(V2 / 'sonuc/opus_kimliksiz/puan.csv').query("tur=='C'").set_index('saha').kimliksiz, pd.read_csv(V2 / 'sonuc/opus_yineleme/puan.csv').query("tur=='C'").set_index('saha').puan]); e['arazi'] = C.reindex(e.index)
print('görünüm içi standart sapma', q['ss'].median().round(1).to_dict(), '| tanınan', e[['tan_P', 'tan_E']].sum().to_dict(), '| hedefe çizim', e[['isabet_P', 'isabet_E']].mean().round(2).to_dict())
print('ortanca puan', e[['puan_P', 'puan_E', 'arazi']].median().round(0).to_dict()); out = []
def satir(kume, kiyas, p, c):
    p, c = np.array(p, float), np.array(c, float); s = ~(np.isnan(p) | np.isnan(c)); p, c = p[s], c[s]
    if len(p) < 5: return
    v = np.where(p > c, 1, np.where(p == c, .5, 0)); a, b = bs(len(p), lambda i: auc(p[i], c[i])), bs(len(p), lambda i: v[i].mean())
    out.append(dict(kume=kume, kiyas=kiyas, n=len(p), auc=auc(p, c), auc_alt=a[0], auc_ust=a[1], cift=v.mean(), cift_alt=b[0], cift_ust=b[1], p=binomtest(int(v.sum()), len(v)).pvalue))
K = {'ANA: bütün çiftler, üç görünüm ortalaması': e.fark > -1, 'ikisi de tanınmayan': ~(e.tan_P | e.tan_E), 'yanardağ tanınmayan': ~e.tan_E, 'kaldera 2,6–23 Ma': e.kaldera_ma < 23, 'kaldera 23–70 Ma': e.kaldera_ma >= 23,
     'aşınma ya da göçme çukuru yazılı yanardağlar çıkınca': ~e.oyuk.astype(bool), 'iyi eşleşen (engebe farkı ≤ 0,6; yaş oranı ≤ 2,5; çap oranı 0,5–2)': (e.fark <= .6) & (e.yas_orani <= 2.5) & e.cap_orani.between(.5, 2)}
for k, s in K.items(): satir(k, 'kaldera–yanardağ', e[s].puan_P, e[s].puan_E)
satir('yalnız ilk görünüm', 'kaldera–yanardağ', e.ilk_P, e.ilk_E); satir('yalnız ilk görünüm', 'yanardağ–arazi', e.ilk_E, e.arazi); satir('yalnız ilk görünüm', 'kaldera–arazi', e.ilk_P, e.arazi)
o = pd.DataFrame(out).round(3); print(o.to_string(index=False)); print(e.sort_values('puan_E', ascending=False)[['yanardag', 'yanardag_ma', 'oyuk', 'puan_E', 'tan_E']].head(8).round(1).to_string())
if not SAHTE:
    for ad, t in (('puan', d), ('cift', e.reset_index()), ('ozet', o)): t.round(3).to_csv(CIK / f'{ad}.csv', index=False, encoding='utf-8-sig')
