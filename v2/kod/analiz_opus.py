"""Opus kollarının önceden yazılmış çözümlemesi. `--sahte` gerçek yanıt olmadan uçtan uca sınar; `--guc` örneklem gücünü hesaplar."""
import argparse, json, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
import opus
V2 = opus.V2; N, M = opus.N, 40.; NB = 4000
GR = {'G1': ['G1'], 'G2': ['G2'], 'G3': ['G3'], 'G4': ['G4'], 'Kuvaterner': ['G1', 'G2'], 'Kuvaterner öncesi': ['G3', 'G4']}
def auc(p, k): r = rankdata(np.r_[p, k]); return (r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / len(p) / len(k)
def bs(n, f, tohum=7): g = np.random.default_rng(tohum); return np.percentile([f(g.integers(0, n, n)) for _ in range(NB)], [2.5, 97.5])
def hedef(s, hx, hy, D, tol, ayna):
    """Hedefle eşleşen adayların en yüksek puanı; eşleşme yoksa 0."""
    e = [0]
    for c in s['candidates']:
        x = N - 1 - c['x'] if ayna else c['x']; d = np.sqrt(c['major'] * c['minor']) * M
        if np.hypot(x - hx, c['y'] - hy) * M <= tol and .5 <= d / D <= 2: e.append(max(1, c['score']))
    return max(e)
def tablo(Y):
    out = []
    for o in json.loads((V2 / 'sonuc/pencereler.json').read_text('utf8')):
        for kol in ('O', 'OA'):
            y = Y.get(f"{kol}-{o['kod']}"); s = y and y['sonuc']
            for t, tol in (('9km', max(.4 * o['D'], 9000)), ('04D', .4 * o['D'])):
                out.append(dict(saha=o['saha'], kod=o['kod'], tur=o['tur'], grup=o['grup'], ma=o['ma'], kol=kol, tol=t, pencere=s['window_score'] if s else np.nan,
                                hedef=hedef(s, o['hx'], o['hy'], o['D'], tol, kol == 'OA') if s else np.nan))
    return pd.DataFrame(out)
def coz(d, at=()):
    out = []
    for (kol, tol), g in d[~d.saha.isin(at)].groupby(['kol', 'tol']):
        w = g.pivot(index='saha', columns='tur', values=['hedef', 'pencere']).dropna(); m = g.drop_duplicates('saha').set_index('saha').loc[w.index]
        for ad, G in GR.items():
            q = w[m.grup.isin(G)]
            if len(q) < 3: continue
            hp, hc, pp, pc = (q[k].values.astype(float) for k in (('hedef', 'P'), ('hedef', 'C'), ('pencere', 'P'), ('pencere', 'C')))
            f = (hp > 0).astype(float) - (hc > 0); a = bs(len(q), lambda i: f[i].mean()); b = bs(len(q), lambda i: auc(pp[i], pc[i]))
            out.append(dict(kol=kol, tol=tol, grup=ad, n=len(q), isabet=(hp > 0).mean(), sans=(hc > 0).mean(), fark=f.mean(), alt=a[0], ust=a[1], pencere_auc=auc(pp, pc), p_alt=b[0], p_ust=b[1]))
        r = spearmanr(np.log10(m.ma.astype(float)), (w[('hedef', 'P')] - w[('hedef', 'C')]).astype(float)); print(kol, tol, 'yaşla Spearman %.2f p=%.3f' % r)
    return pd.DataFrame(out).round(2)
def tanima(Y, esik=150):
    """Yanıtın verdiği enlem boylam gerçek pencere merkezine esik km'den yakınsa saha tanınmış sayılır."""
    from pyproj import Transformer
    out = []
    for o in json.loads((V2 / 'sonuc/pencereler.json').read_text('utf8')):
        y = Y.get('T-' + o['kod'])
        if not y or not y['sonuc']: continue
        s = y['sonuc']; lo, la = Transformer.from_crs(o['epsg'], 4326, always_xy=True).transform(o['x'], o['y']); a = np.radians([la, s['latitude'], lo, s['longitude']])
        k = 6371 * np.arccos(np.clip(np.sin(a[0]) * np.sin(a[1]) + np.cos(a[0]) * np.cos(a[1]) * np.cos(a[2] - a[3]), -1, 1))
        out.append(dict(saha=o['saha'], ad=o['ad'], tahmin=s['place'], ulke=s['country'], guven=s['confidence'], uzaklik_km=round(k), tanindi=k <= esik))
    return pd.DataFrame(out)
def kapadokya(Y, d):
    """Yayımlanmış öneriler: merkezi pencerenin kenarından en az 10 km içeride olan bütün pencerelerdeki ortalama hedef puanı ve kıyastaki olabilirlik oranı."""
    o = pd.read_csv(V2 / 'sonuc/kapadokya_oneriler.csv', encoding='utf-8-sig'); K = json.loads((V2 / 'sonuc/kapadokya_pencereler.json').read_text('utf8')); out = []
    k = d[(d.tol == '9km') & d.grup.isin(['G3', 'G4'])].dropna()
    for r in o.itertuples():
        L = []
        for p in K:
            hx, hy = N / 2 + (r.x - p['x']) / M, N / 2 - (r.y - p['y']) / M
            if min(hx, hy, N - hx, N - hy) * M < 10000: continue
            for kol in ('O', 'OA'):
                y = Y.get(f"{kol}-{p['kod']}")
                if y and y['sonuc']: L.append(hedef(y['sonuc'], hx, hy, r.D_km * 1000, max(400 * r.D_km, 9000), kol == 'OA'))
        if not L: continue
        s = float(np.mean([v > 0 for v in L])); P, C = k[k.tur == 'P'].hedef > 0, k[k.tur == 'C'].hedef > 0
        lo = lambda q: ((q.sum() + .5) / (len(q) + 1)); v, y_ = lo(P) / lo(C), (1 - lo(P)) / (1 - lo(C))
        out.append(dict(oneri=r.oneri, bakis=len(L), isabet_orani=round(s, 2), ort_puan=round(np.mean(L), 1), olabilirlik_isabet=round(v, 2), olabilirlik_iska=round(y_, 2)))
    return pd.DataFrame(out)
def sahte(p):
    g = np.random.default_rng(1); Y = {}
    for kol, kod in opus.isler():
        o = next((q for q in json.loads((V2 / 'sonuc/pencereler.json').read_text('utf8')) if q['kod'] == kod), None)
        if kol == 'T': s = dict(place='x', country='y', latitude=float(g.uniform(-60, 60)), longitude=float(g.uniform(-180, 180)), confidence=5)
        else:
            C = []
            if o and o['tur'] == 'P' and g.random() < p[o['grup']]:
                x = o['hx'] + g.normal(0, 40); C.append(dict(x=N - 1 - x if kol == 'OA' else x, y=o['hy'], major=o['D'] / M * 1.2, minor=o['D'] / M * .9, angle=0, score=int(g.integers(30, 90)), form='other', evidence='', against=''))
            if g.random() < .3: C.append(dict(x=float(g.uniform(300, 1200)), y=float(g.uniform(300, 1200)), major=400., minor=300., angle=0, score=int(g.integers(5, 60)), form='other', evidence='', against=''))
            s = dict(window_score=max([c['score'] for c in C], default=int(g.integers(0, 15))), candidates=C)
        Y[f'{kol}-{kod}'] = dict(sonuc=opus.denetle(kol, s))
    return Y
def guc():
    """Kuvaterner öncesi grupta (n = 30 çift) isabet farkının %95 alt ucunun sıfırı geçme olasılığı."""
    g = np.random.default_rng(5); n = 30; print('şans  gerçek isabet -> güç')
    for c in (.05, .1, .2):
        print(c, {p: round(float(np.mean([np.percentile((f := (g.random(n) < p).astype(float) - (g.random(n) < c))[g.integers(0, n, (600, n))].mean(1), 2.5) > 0 for _ in range(600)])), 2) for p in (.2, .3, .4, .5, .6)})
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--sahte', action='store_true'); a.add_argument('--guc', action='store_true'); a = a.parse_args()
    if a.guc: guc(); sys.exit()
    Y = sahte(dict(G1=.8, G2=.6, G3=.4, G4=.2)) if a.sahte else opus.yanitlar()
    if not Y: sys.exit('Yanıt yok; önce opus.py gonder')
    ek = Path(tempfile.mkdtemp()) if a.sahte else opus.CIK; yaz = lambda d, ad: (print(d.to_string(index=False)), d.to_csv(ek / ad, index=False, encoding='utf-8-sig'))
    d = tablo(Y); d.to_csv(ek / 'puan.csv', index=False, encoding='utf-8-sig'); print('eksik yanıt', int(d[d.tol == '9km'].pencere.isna().sum())); yaz(coz(d), 'ozet.csv')
    t = tanima(Y); yaz(t[t.tanindi] if len(t) else t, 'tanima.csv')
    if len(t) and t.tanindi.any(): print('tanınan', int(t.tanindi.sum()), 'saha çıkarılınca:'); yaz(coz(d, set(t[t.tanindi].saha)), 'ozet_taninmayan.csv')
    yaz(kapadokya(Y, d), 'kapadokya.csv')
