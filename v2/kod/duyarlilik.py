"""Kaldera kıyaslarının örnekleme duyarlılığı: veritabanı (CCDB) dışından eklenen altı kaldera çıkınca ve yalnız merkezi veritabanından
alınan ilk tur kalderalarıyla. Protokollerde yoktur, sonradan yapılmıştır (23 Aralık 2026). Yalnız kayıtlı puanları okur; model çağrısı
yapmaz, kilitli dosyaları değiştirmez. Aralıklar kilitli çözümlemelerin işleviyle (analiz_opus.bs) hesaplanır; önce bütün çiftlerin
kayıtlı sonucunu yeniden ürettiği denetlenir. Çıktı: sonuc/duyarlilik/ozet.csv. python duyarlilik.py"""
import numpy as np, pandas as pd
from scipy.stats import binomtest
from analiz_opus import V2, auc, bs

S = V2 / 'sonuc'; CIK = S / 'duyarlilik'; out = []


def satir(kiyas, kume, p, c):
    p, c = np.array(p, float), np.array(c, float); s = ~(np.isnan(p) | np.isnan(c)); p, c = p[s], c[s]; v = np.where(p > c, 1, np.where(p == c, .5, 0)); a = bs(len(p), lambda i: auc(p[i], c[i]))
    out.append(dict(kiyas=kiyas, kume=kume, n=len(p), auc=auc(p, c), auc_alt=a[0], auc_ust=a[1], dogru=v.sum(), cift=v.mean(), p=binomtest(int(v.sum()), len(v)).pvalue))


ilk = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); ilk = ilk[ilk.grup.isin(['G3', 'G4'])].pivot(index='saha', columns='tur', values='kimliksiz')
y = pd.read_csv(S / 'opus_yineleme/puan.csv'); y = y[y.grup == 'yasli']; ek = set(y.saha[y.kaynak == 'ek']); yeni = y.pivot(index='saha', columns='tur', values='puan'); e = pd.read_csv(S / 'opus_eski/cift.csv').set_index('saha')
assert len(ek) == 6 and len(ilk) == 30 and len(yeni) == 18 and set(e.index) == set(ilk.index) | set(yeni.index)
db = lambda t: t[~t.index.isin(ek)]
for ad, f in (('bütün', lambda t: t), ('altı ek kaldera çıkınca', db)):
    satir('yineleme: kaldera–arazi', ad, f(yeni).P, f(yeni).C); satir('yineleme: kaldera–yanardağ', ad, f(yeni).P, f(yeni).V)
    satir('iki tur: kaldera–arazi', ad, np.r_[ilk.P, f(yeni).P], np.r_[ilk.C, f(yeni).C]); satir('yaşlı kaldera–yaşlı yanardağ', ad, f(e).puan_P, f(e).puan_E)
satir('yaşlı kaldera–yaşlı yanardağ', 'yalnız ilk turun kalderaları', e.loc[ilk.index].puan_P, e.loc[ilk.index].puan_E)
t = e.loc[~e.index.isin(ek) & ~e.oyuk.astype(bool)]; satir('yaşlı kaldera–yaşlı yanardağ', 'altı ek kaldera ve çukur yazılı yanardağlar çıkınca', t.puan_P, t.puan_E)
o = pd.DataFrame(out).round(3); ky, ke = pd.read_csv(S / 'opus_yineleme/ozet.csv'), pd.read_csv(S / 'opus_eski/ozet.csv'); b = o[o.kume == 'bütün'].set_index('kiyas')
for k, r in (('yineleme: kaldera–arazi', ky[(ky.kume == 'yeni') & (ky.grup == 'yasli') & (ky.kiyas == 'C')]), ('yineleme: kaldera–yanardağ', ky[(ky.kume == 'yeni') & (ky.grup == 'yasli') & (ky.kiyas == 'V')]),
             ('iki tur: kaldera–arazi', ky[(ky.kume == 'ilk + yeni') & (ky.grup == 'yasli')]), ('yaşlı kaldera–yaşlı yanardağ', ke[ke.kume.str.startswith('ANA')])):
    assert len(r) == 1 and int(r.n.iloc[0]) == b.n[k] and all(abs(float(r[a].iloc[0]) - b.loc[k, a]) < 2e-3 for a in ('auc', 'auc_alt', 'auc_ust', 'p')), (k, r, b.loc[k])
CIK.mkdir(exist_ok=True); o.to_csv(CIK / 'ozet.csv', index=False, encoding='utf-8-sig'); print(o.to_string(index=False)); print('çıkan altı kaldera:', sorted(y.ad[(y.kaynak == 'ek') & (y.tur == 'P')]))
