"""Sayısal kollar: hedef konumunda pozitif / sanal hedef karşılaştırması ve pencere düzeyi AUC."""
import pandas as pd
from scipy.stats import rankdata, spearmanr
from ortak import *
from sayisal import ADIM, YARICAP
c = np.arange(ADIM // 2, N, ADIM); Y, X = np.meshgrid(c, c, indexing='ij'); L = al(SONUC / 'pencereler.json')
def auc(p, k): r = rankdata(np.r_[p, k]); return (r[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / len(p) / len(k)
def bs(d, f, n=4000):
    g = np.random.default_rng(7); v = [f(d.iloc[g.integers(0, len(d), len(d))]) for _ in range(n)]; return np.percentile(v, [2.5, 97.5])
satir = []
for o in L:
    q = np.load(VERI / 'puan' / (o['kod'] + '.npz')); u = np.hypot(X - o['hx'], Y - o['hy']) * W / N
    r = (2 * YARICAP / o['D'] >= .5) & (2 * YARICAP / o['D'] <= 2)
    for k in ('S', 'S2'):
        P = np.nan_to_num(q[k], nan=-1.)
        for ad, tol in (('04D', .4 * o['D']), ('9km', max(.4 * o['D'], 9000))):
            yer = (u <= tol)[None] & r[:, None, None]
            h = P[yer].max(); satir.append(dict(saha=o['saha'], ad=o['ad'], tur=o['tur'], grup=o['grup'], ma=o['ma'], kol=k, tol=ad, hedef=h, pencere=P.max(),
                                                yuzde=float((P[r].ravel() < h).mean())))
d = pd.DataFrame(satir); d.to_csv(SONUC / 'sayisal_puan.csv', index=False, encoding='utf-8-sig'); out = []
for (k, t), g in d.groupby(['kol', 'tol']):
    w = g.pivot(index='saha', columns='tur', values=['hedef', 'pencere']); m = g.drop_duplicates('saha').set_index('saha')
    w['ma'], w['grup'] = m.ma, m.grup
    for ad, alt in (('G1', w[w.grup == 'G1']), ('G2', w[w.grup == 'G2']), ('G3', w[w.grup == 'G3']), ('G4', w[w.grup == 'G4']),
                    ('Kuvaterner', w[w.grup.isin(['G1', 'G2'])]), ('Kuvaterner öncesi', w[w.grup.isin(['G3', 'G4'])])):
        f = lambda q: auc(q[('hedef', 'P')].values, q[('hedef', 'C')].values); h = lambda q: auc(q[('pencere', 'P')].values, q[('pencere', 'C')].values)
        a, b = bs(alt, f); e, i = bs(alt, h)
        out.append(dict(kol=k, tol=t, grup=ad, n=len(alt), hedef_auc=f(alt), alt=a, ust=b, pencere_auc=h(alt), p_alt=e, p_ust=i))
    print(k, t, 'yaş ile Spearman (P-C hedef farkı): %.2f p=%.3f' % spearmanr(np.log10(w.ma.astype(float)), (w[('hedef', 'P')] - w[('hedef', 'C')]).astype(float)))
o = pd.DataFrame(out).round(2); o.to_csv(SONUC / 'sayisal_ozet.csv', index=False, encoding='utf-8-sig'); print(o.to_string(index=False))
