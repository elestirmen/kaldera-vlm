"""Hakem incelemesinden (23 Aralık 2026) sonra yapılan, protokollerde bulunmayan betimleyici hesaplar. Yalnız kayıtlı yanıtları ve sonuç
dosyalarını okur; model çağrısı yapmaz, kilitli dosyaları değiştirmez. Çıktı: sonuc/hakem_duzeltme/ (ozet.json, kapadokya_gorunum.csv,
kapadokya_yer.csv). python hakem_duzeltme.py"""
import json, numpy as np, pandas as pd, statsmodels.api as sm
from pyproj import Transformer
from scipy.spatial.distance import cdist
from scipy.stats import mannwhitneyu, fisher_exact, binomtest, spearmanr
from analiz_volkan import V2, ESIK, B, esle, olc, tepe
from volkan_kapsam import icte, M
from volkan_kayit import KUME
from volkan_s1 import oku, ga

S = V2 / 'sonuc'; C = S / 'opus_volkan'; CIK = S / 'hakem_duzeltme'; N = 1512; R = {}
xy = lambda t: t[['x', 'y']].values.astype(float); al = lambda f: json.loads(f.read_text('utf8')); auc = lambda a, b: float(mannwhitneyu(a, b).statistic / len(a) / len(b))
ED = Transformer.from_crs(23036, 32636, always_xy=True); ed = lambda q: np.c_[ED.transform(q[:, 0], q[:, 1], direction='INVERSE')]; yv = lambda v, n=3: round(float(v), n)


def utm(o, px, py):
    """kimliksiz.yap içindeki dönüşümün tersi: pencere pikselinden harita koordinatına."""
    m = o['w'] / N; qx, qy = ((N - 1 - px) if o['ayna'] else px) - (N / 2 - .5), py - (N / 2 - .5); a = np.radians(o['aci']); return o['x'] + (qx * np.cos(a) - qy * np.sin(a)) * m, o['y'] - (qx * np.sin(a) + qy * np.cos(a)) * m


def kapadokya():
    """Öneri ve rastgele yerler: hedefle örtüşen yapının puanı; rastgele yerlerin pencerelerinde çizilen yapının öneri olup olmadığı."""
    Z = [o for o in al(S / 'kimliksiz.json') if o['grup'] == 'Z']; on = pd.read_csv(S / 'kapadokya_oneriler.csv', encoding='utf-8-sig'); Y = {r.oneri: (r.x, r.y, r.D_km * 1000) for r in on.itertuples()}; q = pd.read_csv(S / 'opus_kimliksiz/kapadokya.csv')
    assert max(np.hypot(*(np.array(utm(o, o['px'], o['py'])) - [o['hx'], o['hy']])) for o in Z) < 1; ortus = lambda x, y, cap, h: np.hypot(x - h[0], y - h[1]) <= .4 * h[2] and .5 <= cap / h[2] <= 2; G = []
    for o in Z:
        y = al(S / f"opus_kimliksiz/yanit/D-{o['kod']}.json")['sonuc']; t = al(S / f"opus_kimliksiz/yanit/TD-{o['kod']}.json")['sonuc'] if (S / f"opus_kimliksiz/yanit/TD-{o['kod']}.json").exists() else None; m = o['w'] / N; L = []
        for c in y['candidates']: x, yy = utm(o, c['x'], c['y']); cap = np.sqrt(c['major'] * c['minor']) * m; L.append(dict(puan=c['score'], x=x, y=yy, cap=cap, hedef=ortus(x, yy, cap, (o['hx'], o['hy'], o['D'])), oneri=[k for k, h in Y.items() if k != o['ad'] and ortus(x, yy, cap, h)]))
        b = max(L, key=lambda c: c['puan']) if L else None
        G.append(dict(kod=o['kod'], ad=o['ad'], tur=o['tur'], D_km=o['D'] / 1000, w_km=round(o['w'] / 1000, 1), puan=y['window_score'], cizim=len(L), ortusme=any(c['hedef'] for c in L), hedef_puan=max([c['puan'] for c in L if c['hedef']], default=0),
                      en_yuksek_oneri='; '.join(b['oneri']) if b else '', herhangi_oneri='; '.join(sorted({k for c in L for k in c['oneri']}))))
    g = pd.DataFrame(G); g = g.merge(q.assign(kod=[o['kod'] for o in Z if (S / f"opus_kimliksiz/yanit/D-{o['kod']}.json").exists()])[['kod', 'isabet', 'tanindi']], on='kod'); assert (g.ortusme == g.isabet.astype(bool)).all() and len(g) == 108
    g.to_csv(CIK / 'kapadokya_gorunum.csv', index=False, encoding='utf-8-sig'); T = Transformer.from_crs(32636, 4326, always_xy=True); bv = pd.read_csv(S / 'volkan_buyuk.csv')
    y = g.groupby(['tur', 'ad'], sort=False).agg(D_km=('D_km', 'first'), puan=('puan', 'mean'), ortusme=('ortusme', 'sum'), hedef_puan=('hedef_puan', 'mean'), tanindi=('tanindi', 'sum'), oneri_gorunum=('en_yuksek_oneri', lambda s: int((s != '').sum())), oneri=('en_yuksek_oneri', lambda s: '; '.join(sorted({k for v in s for k in v.split('; ') if k}))),
                                                herhangi_gorunum=('herhangi_oneri', lambda s: int((s != '').sum()))).reset_index()
    h = {o['ad']: (o['hx'], o['hy']) for o in Z}; y['x'] = [h[a][0] for a in y.ad]; y['y'] = [h[a][1] for a in y.ad]; lo, la = T.transform(y.x.values, y.y.values); y['lon'], y['lat'] = lo.round(3), la.round(3); d = cdist(xy(y), xy(bv)); y['buyuk_volkan'] = bv.ad.values[d.argmin(1)]; y['buyuk_km'] = (d.min(1) / 1000).round(1)
    y.to_csv(CIK / 'kapadokya_yer.csv', index=False, encoding='utf-8-sig'); print(y.round(1).to_string()); r = y[y.tur == 'rastgele']; o = y[y.tur == 'öneri']; o7 = o[~o.ad.isin(['Genç Acıgöl', 'Nevşehir–Acıgöl'])]; temiz = r[r.oneri_gorunum == 0]; kirli = r[r.oneri_gorunum > 0]; mw = lambda a, b: dict(auc=yv(auc(a, b)), p=yv(mannwhitneyu(a, b).pvalue, 4))
    tn = g[~g.tanindi.astype(bool)].groupby(['tur', 'ad']).agg(hedef_puan=('hedef_puan', 'mean'), ortusme=('ortusme', 'sum'), n=('puan', 'size')).reset_index(); t7 = tn[(tn.tur == 'öneri') & tn.ad.isin(o7.ad)]; tr_ = tn[tn.tur == 'rastgele']
    R['kapadokya'] = dict(rastgele=dict(n=len(r), ortusme_gorunum=int(r.ortusme.sum()), gorunum=4 * len(r), ortusen_yer={a.ad: int(a.ortusme) for a in r[r.ortusme > 0].itertuples()}, uc_ve_ustu=int((r.ortusme >= 3).sum()), tanindi=int(r.tanindi.sum()), hedef_puan_en_yuksek=yv(r.hedef_puan.max(), 1), hedef_puan_sifir=int((r.hedef_puan == 0).sum()),
                                        oneri_cizilen={a.ad: dict(puan=yv(a.puan, 1), gorunum=int(a.oneri_gorunum), oneri=a.oneri, herhangi=int(a.herhangi_gorunum)) for a in r[(r.oneri_gorunum > 0) | (r.herhangi_gorunum > 0)].itertuples()},
                                        temiz=dict(n=len(temiz), en_dusuk=yv(temiz.puan.min(), 1), en_yuksek=yv(temiz.puan.max(), 1), ortanca=yv(temiz.puan.median(), 1)), oneri_cizilen_ozet=dict(n=len(kirli), en_dusuk=yv(kirli.puan.min(), 1), en_yuksek=yv(kirli.puan.max(), 1), ortanca=yv(kirli.puan.median(), 1))),
                          oneri={a.ad: dict(puan=yv(a.puan, 1), ortusme=int(a.ortusme), hedef_puan=yv(a.hedef_puan, 1), baska_oneri_gorunum=int(a.oneri_gorunum), baska_oneri=a.oneri) for a in o.itertuples()},
                          yedi_oneri=dict(ortusme_gorunum=int(o7.ortusme.sum()), gorunum=4 * len(o7), uc_ve_ustu=int((o7.ortusme >= 3).sum()), fisher_p=yv(fisher_exact([[int((o7.ortusme >= 3).sum()), int((o7.ortusme < 3).sum())], [int((r.ortusme >= 3).sum()), int((r.ortusme < 3).sum())]])[1], 4),
                                          hedef_puan=mw(o7.hedef_puan, r.hedef_puan), pencere_puani_hepsi=mw(o7.puan, r.puan), pencere_puani_temiz=mw(o7.puan, temiz.puan), temizin_ustunde=o7.ad[o7.puan > temiz.puan.max()].tolist(), rastgelenin_ustunde_hedef=o7.ad[o7.hedef_puan > r.hedef_puan.max()].tolist()),
                          taninmayan=dict(oneri={a.ad: [yv(a.hedef_puan, 1), int(a.ortusme), int(a.n)] for a in t7.itertuples()}, rastgele_ortusme=[int(tr_.ortusme.sum()), int(tr_.n.sum())], rastgele_hedef_en_yuksek=yv(tr_.hedef_puan.max(), 1), hedef_puan=mw(t7.hedef_puan, tr_.hedef_puan)))
    b = pd.read_csv(C / 'buyuk_isaret.csv'); R['buyuk_tarama'] = {}
    for ad, (x, yy, D) in {**Y, 'Hasandağ': (*xy(bv[bv.ad == 'Hasandağ'])[0], 10000), 'Koç Dağ': (714900, 4269600, 16000)}.items():
        k = b.assign(km=(np.hypot(b.x - x, b.y - yy) / 1000).round(1)); k = k[k.km <= max(.4 * D, 5000) / 1000]; R['buyuk_tarama'][ad] = [dict(tur=a.tur, puan=a.puan, puan1=a.puan1, puan2=a.puan2, cap_km=yv(a.cap / 1000, 1), km=a.km) for a in k.sort_values('puan', ascending=False).itertuples()]


def tarama():
    A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); K = pd.read_csv(C / 'duzeltilmis_kayit.csv'); K1 = pd.read_csv(C / 's1_kayit.csv'); p, k = xy(P), xy(K); T = tepe(); T = T[(T[:, 0] > B[0]) & (T[:, 0] < B[1]) & (T[:, 1] > B[2]) & (T[:, 1] < B[3])]
    ip, ik, it = icte(ed(p)), icte(K[['x_ed50', 'y_ed50']].values.astype(float)), icte(ed(T)); pi, ki, ti = p[ip], k[ik], T[it][:int(ip.sum())]; m, s = olc(pi, ki), olc(ti, ki); assert (m['isaret'], m['kayit'], m['eslesen']) == (266, 353, 204); a, b = ga(pi, ki, ti), ga(ti, ki); s1 = xy(K[K.kaynak == 'S1']); s1 = s1[icte(K[K.kaynak == 'S1'][['x_ed50', 'y_ed50']].values.astype(float))]
    rg = np.random.default_rng(11); kay = []
    for _ in range(1000): t, r = rg.uniform(0, 2 * np.pi), rg.uniform(2000, 4000); kay.append(olc(pi + [r * np.cos(t), r * np.sin(t)], ki)['F1'])
    R['kapsanan_alan'] = dict(model=dict(isaret=m['isaret'], kayit=m['kayit'], eslesen=m['eslesen'], bulunan=yv(100 * m['bulunan'], 1), kayitli=yv(100 * m['kayitli'], 1), F1=yv(m['F1']), F1_ga=a['F1_ga']),
                              suzgec=dict(isaret=s['isaret'], eslesen=s['eslesen'], bulunan=yv(100 * s['bulunan'], 1), kayitli=yv(100 * s['kayitli'], 1), F1=yv(s['F1']), bulunan_ga=b['bulunan_ga'], kayitli_ga=b['kayitli_ga'], F1_ga=b['F1_ga']), fark_F1=yv(m['F1'] - s['F1']), fark_F1_ga=a['fark_F1_ga'], fark_bulunan_ga=a['fark_bulunan_ga'],
                              kaydirma_F1=yv(np.mean(kay)), kaydirma_975=yv(np.percentile(kay, 97.5)), butun_alandaki_isaretlerin_kapsam_ici=dict(model=int(ip.sum()), suzgec=int(it[:len(P)].sum()), n=len(P)), olculmus=dict(kayit=len(s1), model=olc(pi, s1)['eslesen'], suzgec=olc(ti, s1)['eslesen']),
                              rastgele_tepe_F1={n: yv(np.mean([olc(T[it][:n][rg.choice(n, len(pi), False)], ki)['F1'] for _ in range(200)])) for n in (1000, 2000)})
    R['uzaklik'] = {t: dict(model=yv(olc(p, k, t)['F1']), model_bulunan=yv(100 * olc(p, k, t)['bulunan'], 1), suzgec=yv(olc(T[:len(P)], k, t)['F1'])) for t in (150, 250, 300, 500, 750, 1000)}
    e, _ = esle(p, k); R['tur_taban'] = dict(eslesen=len(e), koni=int((K.tur.values[e[:, 1]] == 'koni').sum()), hepsi_koni_uyum=yv(100 * (K.tur.values[e[:, 1]] == 'koni').mean(), 1))
    z = lambda v: (v - v.mean()) / v.std(); X = pd.DataFrame(dict(yuk=z(np.log(K1.yuk)), cap=z(np.log(K1.cap)), kubbe=(K1.tur == 'dom').astype(float))); y = K1.bulundu.astype(float); kd = K[K.kaynak == 'S1'].reset_index(drop=True); assert len(kd) == len(K1) and np.allclose(xy(kd), xy(K1), atol=1)
    q = np.c_[kd[['x_ed50', 'y_ed50']].values.astype(float), np.ones(len(kd))] @ M; uz = np.array([np.hypot(np.clip(np.maximum(u - q[:, 0], q[:, 0] - s), 0, None), np.clip(np.maximum(v - q[:, 1], q[:, 1] - w), 0, None)) for u, v, s, w in KUME.values()]); bolge = np.array(list(KUME))[uz.argmin(0)]   # en yakın kapsam dikdörtgeni (makale_tablo ile aynı)
    Xa = pd.concat([X, pd.get_dummies(pd.Series(bolge), drop_first=True).astype(float)], axis=1); R['lojistik_alan'] = pd.Series(bolge).value_counts().to_dict(); R['lojistik'] = dict(spearman_yuk_cap=yv(spearmanr(K1.yuk, K1.cap)[0], 2), n=len(K1))
    for ad, c, D in (('yuk', ['yuk'], X), ('cap', ['cap'], X), ('yuk_cap', ['yuk', 'cap'], X), ('yuk_cap_tur', ['yuk', 'cap', 'kubbe'], X), ('yuk_cap_tur_alan', list(Xa.columns), Xa)):
        f = sm.Logit(y, sm.add_constant(D[c])).fit(disp=0); R['lojistik'][ad] = dict(aic=yv(f.aic, 1), **{v: dict(katsayi=yv(f.params[v], 2), oran=yv(np.exp(f.params[v]), 2), p=yv(f.pvalues[v], 4)) for v in ('yuk', 'cap', 'kubbe') if v in c})


def sayisallastirma():
    Sv = oku(); Y = pd.read_csv(S / 'volkan_kayit.csv'); kd = np.flatnonzero(Y.tur.isin(['koni', 'dom'])); e, u = esle(xy(Sv), xy(Y)[kd]); e[:, 1] = kd[e[:, 1]]; f = xy(Y)[e[:, 1]] - xy(Sv)[e[:, 0]]; q = u < 250; g = lambda t: np.c_[t.x / 1e5, t.y / 1e6, np.ones(len(t))]
    M = np.linalg.lstsq(g(Y.iloc[e[q, 1]]), -f[q], rcond=None)[0]; h = np.hypot(*(f + g(Y.iloc[e[:, 1]]) @ M).T); ic = lambda t: (t.x > B[0]) & (t.x < B[1]) & (t.y > B[2]) & (t.y < B[3]); a = ic(Sv).values[e[:, 0]]
    R['sayisallastirma'] = dict(ek_tablo=len(Sv), haritada_karsiligi_olan=len(e), olmayan=len(Sv) - len(e), kalan_ortanca_m=round(float(np.median(h))), kalan_yuzde90_m=round(float(np.percentile(h, 90))), kalan_en_cok_m=round(float(h.max())), tur_ayni=yv(100 * (Sv.tur.values[e[:, 0]] == Y.tur.values[e[:, 1]]).mean(), 1),
                                tarama_alaninda=dict(ek_tablo=int(ic(Sv).sum()), karsiligi_olan=int(a.sum()), kalan_ortanca_m=round(float(np.median(h[a]))), kalan_yuzde90_m=round(float(np.percentile(h[a], 90)))), harita=dict(simge=len(Y), tarama_alaninda=int(ic(Y).sum()), tur=Y.tur.value_counts().to_dict()))


def kaldera():
    p = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); y = pd.read_csv(S / 'opus_yineleme/puan.csv'); p['g'] = np.where(p.ma < 2.6, 'genc', 'yasli'); a = p.rename(columns={'kimliksiz': 'puan', 'kimliksiz_hata_km': 'hata_km'})[['saha', 'tur', 'g', 'puan', 'hata_km', 'ma', 'isabet']].assign(d=1)
    b = y.rename(columns={'grup': 'g'})[['saha', 'tur', 'g', 'puan', 'hata_km', 'ma', 'isabet']].assign(d=2); h = pd.concat([a, b], ignore_index=True); h['tan'] = h.hata_km <= 150; h['s'] = h.d.astype(str) + h.saha
    R['tanima'] = {f'{d}_{g}_{t}': [int(q.tan.sum()), len(q)] for (d, g, t), q in h.groupby(['d', 'g', 't' if False else 'tur'])}; R['tanima']['iki_tur'] = {f'{g}_{t}': [int(q.tan.sum()), len(q)] for (g, t), q in h[h.tur.isin(['P', 'C'])].groupby(['g', 'tur'])}
    R['ortusme'] = {f'{d}_{g}_{t}': [int(q.isabet.astype(float).sum()), int(q.isabet.notna().sum())] for (d, g, t), q in h.groupby(['d', 'g', 'tur'])}
    P = h[h.tur == 'P'].set_index('s'); K = h[h.tur == 'C'].set_index('s'); J = P.join(K, rsuffix='_k', how='inner').dropna(subset=['puan', 'puan_k']); R['cift'] = {}
    for g in ('genc', 'yasli'):
        for ad, m in (('hepsi', J.g == g), ('ikisi_de_taninmayan', (J.g == g) & ~J.tan & ~J.tan_k), ('kaldera_taninmayan', (J.g == g) & ~J.tan), ('kaldera_taninan', (J.g == g) & J.tan)):
            q = J[m]; R['cift'][f'{g}_{ad}'] = dict(n=len(q), auc=yv(auc(q.puan, q.puan_k)) if len(q) else None, dogru=float((q.puan > q.puan_k).sum() + .5 * (q.puan == q.puan_k).sum()))
    k = h[h.tur == 'P'].dropna(subset=['puan']).copy(); k['yas'] = np.log10(k.ma); k['t'] = k.tan.astype(float); R['yas_ve_tanima'] = dict(n=len(k))
    for ad, c in (('yas', ['yas']), ('yas_tanima', ['yas', 't'])): f = sm.OLS(k.puan, sm.add_constant(k[c])).fit(cov_type='HC3'); R['yas_ve_tanima'][ad] = {v: dict(katsayi=yv(f.params[v], 1), p=yv(f.pvalues[v], 4)) for v in c} | dict(r2=yv(f.rsquared, 2))
    o = pd.read_csv(S / 'opus/ozet.csv'); R['aynali_kol'] = {r.grup: dict(n=int(r.n), auc=yv(r.pencere_auc, 2), alt=yv(r.p_alt, 2), ust=yv(r.p_ust, 2)) for r in o[(o.kol == 'OA') & (o.tol == '04D') & o.grup.isin(['Kuvaterner', 'Kuvaterner öncesi'])].itertuples()}
    L = []
    for o in al(S / 'pencereler.json'):
        f = S / f"opus_kimliksiz/yanit/TA-{o['kod']}.json"
        if f.exists(): t = al(f)['sonuc']; lo, la = Transformer.from_crs(o['epsg'], 4326, always_xy=True).transform(o['x'], o['y']); q = np.radians([la, t['latitude'], lo, t['longitude']]); L.append(12742 * np.arcsin(np.sqrt(np.sin((q[1] - q[0]) / 2) ** 2 + np.cos(q[0]) * np.cos(q[1]) * np.sin((q[3] - q[2]) / 2) ** 2)))
    R['aynali_kol']['yer_sorusu'] = [int((np.array(L) <= 150).sum()), len(L)]
    w = binomtest(3, 24).proportion_ci(method='wilson'); R['tarama_tanima_3_24'] = [yv(100 * w.low, 1), yv(100 * w.high, 1)]
    m = pd.read_csv(C / 'mta_kiyas.csv'); R['mta'] = {k_: v.sinif.value_counts().to_dict() for k_, v in m.groupby('kume')}


if __name__ == '__main__':
    CIK.mkdir(exist_ok=True); pd.set_option('display.width', 250); kapadokya(); tarama(); sayisallastirma(); kaldera()
    (CIK / 'ozet.json').write_text(json.dumps(R, indent=1, ensure_ascii=False, default=str), encoding='utf8'); print(json.dumps(R, indent=1, ensure_ascii=False, default=str))
