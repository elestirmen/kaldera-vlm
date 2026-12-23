"""Gönderim öncesi ikinci hakem raporunun (23 Aralık 2026) istediği ek hesaplar. Hepsi sonradan yapılmıştır, protokollerde yoktur.
Yalnız kayıtlı yanıtları ve sonuç dosyalarını okur: model çağrısı yapmaz, kilitli dosyaları ve kayıtlı sonuçları değiştirmez
(volkan_kapsam içe aktarılırken kapsam.csv'yi aynı içerikle yeniden yazar). Kayıtlı sonuçları yeniden ürettiği assert ile denetlenir.
Çıktı sonuc/hakem2/: ozet.json (metne ve Ek Tablo S5'e giren sayılar), tablo3.csv (üstün, eşit ve yenik çift sayıları),
kayit.csv (Ek Tablo S3: taramada kullanılan baca kaydı), tur.csv (Ek Tablo S4: tür çizelgesi). python hakem2.py"""
import contextlib, io, json, warnings
import numpy as np, pandas as pd, statsmodels.api as sm
from pyproj import Transformer
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from scipy.stats import binomtest, fisher_exact, mannwhitneyu
from analiz_opus import V2, auc, bs
with contextlib.redirect_stdout(io.StringIO()):          # volkan_kapsam içe aktarılırken kendi özetini yazdırır
    import volkan_s1 as vs
    from analiz_volkan import ESIK, B, esle, olc, tepe
    from volkan_kapsam import M as HARITA, icte
    from volkan_kayit import KUME, TABLO1

S = V2 / 'sonuc'; C = S / 'opus_volkan'; CIK = S / 'hakem2'; R = {}
xy = lambda t: t[['x', 'y']].values.astype(float); al = lambda f: json.loads(f.read_text('utf8')); yv = lambda v, n=3: round(float(v), n)
ed = lambda q: np.c_[vs.ED.transform(q[:, 0], q[:, 1], direction='INVERSE')]; ga = lambda v: [yv(a) for a in np.percentile(v, [2.5, 97.5])]
icinde = lambda t: (t.x.between(B[0], B[1]) & t.y.between(B[2], B[3])).values; uz = lambda a, b: np.hypot(*(a - b).T)


# ---------------------------------------------------------------- 1. Kayıt: ek tablo ile haritanın birleştirilmesi
S0 = vs.oku(); Y0 = pd.read_csv(S / 'volkan_kayit.csv'); kd = np.flatnonzero(Y0.tur.isin(['koni', 'dom'])); e, u = esle(xy(S0), xy(Y0)[kd]); e[:, 1] = kd[e[:, 1]]; f = xy(Y0)[e[:, 1]] - xy(S0)[e[:, 0]]
g = lambda t: np.c_[t.x / 1e5, t.y / 1e6, np.ones(len(t))]; oturt = lambda i: np.linalg.lstsq(g(Y0.iloc[e[i, 1]]), -f[i], rcond=None)[0]; q = np.flatnonzero(u < 250)
Y = Y0.copy(); Y[['x', 'y']] = xy(Y0) + g(Y0) @ oturt(q); kalan = uz(xy(Y)[e[:, 1]], xy(S0)[e[:, 0]]); assert len(S0) == 265 and len(Y0) == 451 and len(e) == 240 and round(np.median(kalan)) == 80 and round(np.percentile(kalan, 90)) == 221
rg = np.random.default_rng(1); kat = rg.permutation(len(q)) % 10; dis = np.concatenate([uz(xy(Y0)[e[q[kat == k], 1]] + g(Y0.iloc[e[q[kat == k], 1]]) @ oturt(q[kat != k]), xy(S0)[e[q[kat == k], 0]]) for k in range(10)])
Sw, Yw = vs.wgs(S0), vs.wgs(Y); sa, ya = icinde(Sw), icinde(Yw); es = np.zeros(len(S0), bool); es[e[:, 0]] = True; my = np.ones(len(Y), bool); my[e[:, 1]] = False; assert sa.sum() == 193 and ya.sum() == 337
d = cdist(xy(S0)[~es], xy(Y)[my]); en = d.argmin(1); yakin = pd.DataFrame(dict(ad=S0.ad.values[~es], tur=S0.tur.values[~es], alanda=sa[~es], uzak_m=d.min(1).round(), harita_tur=Y.tur.values[my][en]))
cift_sayim = yakin[yakin.alanda & (yakin.uzak_m < 1000) & (yakin.tur == yakin.harita_tur)]
R['kayit'] = dict(ek_tablo=len(S0), harita_simge=len(Y0), harita_tur=Y0.tur.value_counts().to_dict(), ortak=len(e), oturtmada_kullanilan=len(q), tur_ayni_yuzde=yv(100 * (S0.tur.values[e[:, 0]] == Y.tur.values[e[:, 1]]).mean(), 1),
                  kalan_m=dict(ortak_ortanca=round(float(np.median(kalan))), ortak_yuzde90=round(float(np.percentile(kalan, 90))), oturtmaya_katilan_ortanca=round(float(np.median(kalan[q]))), oturtmaya_katilan_yuzde90=round(float(np.percentile(kalan[q], 90))),
                               disarida_birakilan_ortanca=round(float(np.median(dis))), disarida_birakilan_yuzde90=round(float(np.percentile(dis, 90)))),
                  karsiliksiz_ek_tablo=int((~es).sum()), karsiliksiz_alanda=int((~es & sa).sum()), olasi_cift_sayim=[dict(ad=r.ad, tur=r.tur, uzak_m=int(r.uzak_m)) for r in cift_sayim.itertuples()],
                  kaynak_tablo1=dict(koni=sum(v[0] for v in TABLO1.values()), dom=sum(v[1] for v in TABLO1.values())), kaynak_metni=dict(koni=238, dom=195))   # ön baskının metni: satır 323-324

# ---------------------------------------------------------------- 2. Tarama: işaretlerin kayıtla eşlenmesi
A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); L = pd.read_csv(C / 'duzeltilmis_kayit.csv'); p, k = xy(P), xy(L); em, um = esle(p, k); D = cdist(p, k)
bul = np.zeros(len(L), bool); bul[em[:, 1]] = True; s1 = (L.kaynak == 'S1').values; assert len(P) == 337 and len(L) == 357 and len(em) == 208 and (bul == L.bulundu.values).all() and (L.ad[s1].values == S0.ad.values[sa]).all()
ESL = dict(koni='scoria_cone', dom='lava_dome', maar='maar', halka='maar'); kt = L.tur.map(ESL).values; mt = np.full(len(L), 'eşleşmedi', object); mt[em[:, 1]] = P.tur.values[em[:, 0]]; dogru = np.zeros(len(L), bool); dogru[em[:, 1]] = kt[em[:, 1]] == P.tur.values[em[:, 0]]
T = pd.crosstab(L.tur, mt).reindex(index=['koni', 'dom', 'maar', 'halka'], columns=['scoria_cone', 'lava_dome', 'maar', 'composite_volcano', 'caldera', 'eşleşmedi'], fill_value=0); isaretsiz = np.ones(len(P), bool); isaretsiz[em[:, 0]] = False
T.loc['kayıtla eşleşmeyen işaret'] = P.tur[isaretsiz].value_counts().reindex(T.columns, fill_value=0); T['toplam'] = T.sum(1); assert T.loc['dom', 'scoria_cone'] == 64 and T.loc['dom', 'lava_dome'] == 24 and dogru.sum() == 133
ok = (D <= 500) & (P.tur.values[:, None] == kt[None]); i, j = linear_sum_assignment(np.where(ok, D, 1e7)); turlu = int(ok[i, j].sum())
hedef = P.tur.isin(['scoria_cone', 'lava_dome', 'maar']).values; oh = olc(p[hedef], k); yari = D <= .5 * P.cap.values[:, None]; i, j = linear_sum_assignment(np.where(yari, D, 1e7)); ny = int(yari[i, j].sum())
R['tarama'] = dict(tur_ve_konum={t: dict(kayit=int((L.tur == t).sum()), bulunan=int(bul[L.tur == t].sum()), tur_dogru=int(dogru[L.tur == t].sum())) for t in ('koni', 'dom', 'maar', 'halka')}, tur_dogru=int(dogru.sum()), tur_dogru_kayit_yuzde=yv(100 * dogru.mean(), 1),
                   tur_dogru_bulunan_yuzde=yv(100 * dogru.sum() / bul.sum(), 1), F1_tur_ile=yv(2 * dogru.sum() / (len(P) + len(L))), tur_kisitli_esleme=dict(eslesen=turlu, F1=yv(2 * turlu / (len(P) + len(L)))),
                   yalniz_hedef_turler=dict(isaret=int(hedef.sum()), eslesen=oh['eslesen'], bulunan=yv(100 * oh['bulunan'], 1), kayitli=yv(100 * oh['kayitli'], 1), F1=yv(oh['F1'])),
                   uzaklik={t: dict(eslesen=(o := olc(p, k, t))['eslesen'], bulunan=yv(100 * o['bulunan'], 1), kayitli=yv(100 * o['kayitli'], 1), F1=yv(o['F1'])) for t in (300, 500, 750)},
                   isaret_yaricapi=dict(eslesen=ny, bulunan=yv(100 * ny / len(L), 1), kayitli=yv(100 * ny / len(P), 1), F1=yv(2 * ny / (len(P) + len(L))), ortanca_yaricap_m=round(float(np.median(.5 * P.cap)))),
                   cok_komsu=dict(kayit=int(((D <= 500).sum(0) > 1).sum()), isaret=int(((D <= 500).sum(1) > 1).sum())))

# aynı ölçülü bacalar iki koordinat kaynağıyla: ek tablonun (ED50'den çevrilmiş) yeri ve haritadan okunup oturtulmuş yeri
kar = dict(zip(e[:, 0], e[:, 1])); si = np.flatnonzero(sa); var = np.array([s in kar for s in si]); LB = L.copy(); sat = np.flatnonzero(s1)[var]; LB.loc[sat, ['x', 'y']] = xy(Yw)[[kar[s] for s in si[var]]]; eb, _ = esle(p, xy(LB)); bb = np.zeros(len(L), bool); bb[eb[:, 1]] = True
R['tarama']['iki_koordinat'] = dict(ortak_baca=int(var.sum()), ek_tablo_yeriyle_bulunan=int(bul[sat].sum()), harita_yeriyle_bulunan=int(bb[sat].sum()), iki_yer_arasi_ortanca_m=round(float(np.median(uz(k[sat], xy(LB)[sat])))), haritadan_eklenen=dict(kayit=int((~s1).sum()), bulunan=int(bul[~s1].sum())))

# süzgeç: kaydın kapsadığı alanda bütün listenin kırpılması ve aynı sayıda adayın yeniden seçilmesi
Tp = tepe(); Tp = Tp[(Tp[:, 0] > B[0]) & (Tp[:, 0] < B[1]) & (Tp[:, 1] > B[2]) & (Tp[:, 1] < B[3])]; ip, ik, it = icte(ed(p)), icte(L[['x_ed50', 'y_ed50']].values.astype(float)), icte(ed(Tp)); ki = k[ik]
kirp = olc(Tp[:len(P)][it[:len(P)]], ki); yeni = olc(Tp[it][:int(ip.sum())], ki); mi = olc(p[ip], ki); mh = olc(p[ip & hedef], ki); sh = olc(Tp[it][:int((ip & hedef).sum())], ki); assert (mi['isaret'], mi['kayit'], mi['eslesen'], yeni['eslesen'], kirp['isaret']) == (266, 353, 204, 163, 129)
oz = lambda o: dict(isaret=o['isaret'], eslesen=o['eslesen'], bulunan=yv(100 * o['bulunan'], 1), kayitli=yv(100 * o['kayitli'], 1), F1=yv(o['F1']))
R['tarama']['kapsanan_alan'] = dict(kayit=len(ki), model=oz(mi), suzgec_kirpilmis=oz(kirp), suzgec_yeniden_secilmis=oz(yeni), model_yalniz_hedef_turler=oz(mh), suzgec_ayni_sayida=oz(sh))

# kubbeler: kaynağın kendi tür etiketi (soru işaretli olanlar) ve modelin verdiği ad; biçim ölçüleri
K = L[s1].assign(model=mt[s1], bul=bul[s1]); kub = K[K.tur == 'dom']; R['kubbe'] = {}
for ad, t in (('kesin (Lava Dome)', kub[kub.tip == 'Lava Dome']), ('soru isaretli (Lava Dome?)', kub[kub.tip == 'Lava Dome?'])):
    R['kubbe'][ad] = dict(kayit=len(t), bulunan=int(t.bul.sum()), kubbe_denen=int((t.model == 'lava_dome').sum()), koni_denen=int((t.model == 'scoria_cone').sum()), ortanca_yukseklik_m=yv(t.yuk.median(), 0), ortanca_cap_m=yv(t.cap.median(), 0))
a, b = kub[kub.model == 'lava_dome'], kub[kub.model == 'scoria_cone']; bic = lambda t: dict(n=len(t), yukseklik_m=yv(t.yuk.median(), 0), cap_m=yv(t.cap.median(), 0), yukseklik_bolu_cap=yv((t.yuk / t.cap).median(), 3))
R['kubbe']['bulunan_kubbelerin_bicimi'] = dict(kubbe_denen=bic(a), koni_denen=bic(b), p_yukseklik=yv(mannwhitneyu(a.yuk, b.yuk).pvalue, 4), p_cap=yv(mannwhitneyu(a.cap, b.cap).pvalue, 4), p_oran=yv(mannwhitneyu(a.yuk / a.cap, b.yuk / b.cap).pvalue, 4))
kon = K[K.tur == 'koni']; R['kubbe']['koniler'] = {tip: dict(kayit=len(t), bulunan=int(t.bul.sum()), koni_denen=int((t.model == 'scoria_cone').sum())) for tip, t in kon.groupby('tip')}

# lojistik regresyon (ölçülü 193 baca, ayrı eşleme): yüksekliğin iki katına çıkması başına odds oranı, mekânsal bloklarla aralık, tür etkileşimi
K1 = pd.read_csv(C / 's1_kayit.csv'); z = lambda v: (v - v.mean()) / v.std(); ly = np.log(K1.yuk); X = pd.DataFrame(dict(yuk=z(ly), cap=z(np.log(K1.cap)), kubbe=(K1.tur == 'dom').astype(float))); y = K1.bulundu.astype(float); assert len(K1) == 193 and y.sum() == 147
uy = lambda X, y: sm.Logit(y, sm.add_constant(X, has_constant='add')).fit(disp=0); m0 = uy(X, y); assert round(m0.pvalues['yuk'], 3) == .001 and round(m0.pvalues['cap'], 2) == .34
kats = np.log(2) / ly.std(); blok = (K1.x // 10000 * 1000 + K1.y // 10000).astype(int).values; ub = np.unique(blok); rg = np.random.default_rng(7); bk = []
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    for _ in range(2000):
        ix = np.concatenate([np.flatnonzero(blok == b_) for b_ in rg.choice(ub, len(ub))])
        try: bk.append(uy(X.iloc[ix].reset_index(drop=True), y.iloc[ix].reset_index(drop=True)).params['yuk'])
        except Exception: pass
    m1 = uy(X.assign(etkilesim=X.yuk * X.kubbe), y); m2 = uy(pd.DataFrame(dict(l2=np.log2(K1.yuk), kubbe=X.kubbe)), y)
ci = m0.conf_int().loc['yuk'].values; th = lambda h, kb: yv(100 * m2.predict(np.array([[1., np.log2(h), kb]]))[0], 0)
R['regresyon'] = dict(n=len(K1), odds_yukseklik_iki_kat=yv(np.exp(m0.params['yuk'] * kats), 2), wald=[yv(np.exp(c * kats), 2) for c in ci], blok=[yv(np.exp(c * kats), 2) for c in np.percentile(bk, [2.5, 97.5])], blok_sayisi=len(ub), gecerli_yineleme=len(bk),
                      odds_kubbe=yv(np.exp(m0.params['kubbe']), 2), odds_kubbe_wald=[yv(np.exp(c), 2) for c in m0.conf_int().loc['kubbe'].values], p=dict(yuk=yv(m0.pvalues['yuk'], 4), cap=yv(m0.pvalues['cap'], 4), kubbe=yv(m0.pvalues['kubbe'], 4)), p_etkilesim=yv(m1.pvalues['etkilesim'], 3),
                      tahmin_yuzde={f'{h} m': dict(koni=th(h, 0), kubbe=th(h, 1)) for h in (20, 40, 80, 160)})

# ---------------------------------------------------------------- 3. Ek Tablo S3 ve S4
ALAN = dict(EVC='Erciyes', NAVC='Nevşehir–Acıgöl', DVC='Derinkuyu', HKVC='Hasandağ–Keçiboyduran', EMF='Eğrikuyu', KMF='Karapınar'); px = np.where(s1[:, None], np.c_[L[['x_ed50', 'y_ed50']].values.astype(float), np.ones(len(L))] @ HARITA, L[['px', 'py']].values.astype(float))
du = np.array([np.hypot(np.clip(np.maximum(u_ - px[:, 0], px[:, 0] - s_), 0, None), np.clip(np.maximum(v_ - px[:, 1], px[:, 1] - w_), 0, None)) for u_, v_, s_, w_ in KUME.values()]); alan = np.array([ALAN[a_] for a_ in KUME])[du.argmin(0)]
assert pd.Series(alan).value_counts().to_dict() == {'Erciyes': 130, 'Hasandağ–Keçiboyduran': 62, 'Derinkuyu': 61, 'Nevşehir–Acıgöl': 59, 'Eğrikuyu': 45}
lon, lat = Transformer.from_crs(32636, 4326, always_xy=True).transform(L.x.values, L.y.values); EN = dict(koni='scoria cone', dom='lava dome', maar='maar', halka='tuff ring'); MEN = dict(scoria_cone='scoria cone', lava_dome='lava dome', maar='maar', composite_volcano='composite volcano', caldera='caldera')
ku = np.full(len(L), np.nan); kt_ = np.full(len(L), '', object); ku[sat] = kalan[[np.flatnonzero(e[:, 0] == s)[0] for s in si[var]]].round(); kt_[sat] = [EN[Y.tur.values[kar[s]]] for s in si[var]]; kt_[~s1] = L.tur[~s1].map(EN).values
os1 = cdist(k[~s1], xy(Sw)).min(1).round(); cu = dict(zip(cift_sayim.ad, cift_sayim.uzak_m.astype(int))); eu = np.full(len(L), np.nan); eu[em[:, 1]] = um.round(); ep = np.full(len(L), np.nan); ep[em[:, 1]] = P.puan.values[em[:, 0]]
t3 = pd.DataFrame({'No': np.arange(1, len(L) + 1), 'Source': np.where(s1, 'supplementary table', 'map'), 'Name in the source table': L.ad.where(s1, ''), 'Type label in the source table': L.tip.where(s1, ''), 'Type in the record': L.tur.map(EN),
                   'Volcanic field (nearest rectangle)': alan, 'Longitude (° E)': np.where(s1, np.nan, lon.round(5)), 'Latitude (° N)': np.where(s1, np.nan, lat.round(5)), 'Type of the map symbol': kt_, 'Distance to its map symbol after fitting (m)': ku,
                   'Distance to nearest measured vent (m)': np.where(s1, np.nan, np.r_[np.full(s1.sum(), np.nan), os1] if s1[:s1.sum()].all() else np.nan), 'Found': np.where(bul, 'yes', 'no'), 'Distance to matched mark (m)': eu,
                   'Type assigned by the model': pd.Series(mt).map(MEN).fillna('').values, 'Score of the matched mark': ep,
                   'Note': [(f'no map symbol within 500 m; an unmatched symbol of the same type lies {cu[a_]} m away (possible duplicate)' if a_ in cu else 'no map symbol within 500 m') if (s_ and np.isnan(u_)) else '' for a_, s_, u_ in zip(L.ad, s1, ku)]})
assert s1[:s1.sum()].all() and (t3['Note'] != '').sum() == int((~es & sa).sum()) and t3['Distance to its map symbol after fitting (m)'].notna().sum() == var.sum()
TEN = T.rename(index=dict(EN, **{'kayıtla eşleşmeyen işaret': 'marks matching no record'}), columns=dict(MEN, **{'eşleşmedi': 'not found', 'toplam': 'total'})); TEN.index.name = 'Type in the record'

# ---------------------------------------------------------------- 4. Kaldera kıyasları
T3 = []


def cift(deney, kiyas, grup, pp, cc):
    pp, cc = np.asarray(pp, float), np.asarray(cc, float); s = ~(np.isnan(pp) | np.isnan(cc)); pp, cc = pp[s], cc[s]; w, t, l = int((pp > cc).sum()), int((pp == cc).sum()), int((pp < cc).sum()); a = bs(len(pp), lambda i: auc(pp[i], cc[i]))
    T3.append(dict(deney=deney, kiyas=kiyas, grup=grup, n=len(pp), auc=yv(auc(pp, cc)), alt=yv(a[0]), ust=yv(a[1]), ustun=w, esit=t, yenik=l, p_betik=yv(binomtest(int(w + .5 * t), len(pp)).pvalue, 4), p_isaret=yv(binomtest(w, w + l).pvalue, 4))); return pp, cc


ilk = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); ilk = ilk[ilk.tur.isin(['P', 'C'])]; gr = ilk[ilk.tur == 'P'].set_index('saha').grup; G = lambda t, s: t[t.index.map(gr).isin(s)]; io, ik_ = (ilk.pivot(index='saha', columns='tur', values=v) for v in ('ozgun', 'kimliksiz'))
yn = pd.read_csv(S / 'opus_yineleme/puan.csv'); yg = yn[yn.tur == 'P'].set_index('saha').grup; ek = set(yn.saha[yn.kaynak == 'ek']); yp = yn.pivot(index='saha', columns='tur', values='puan'); YG = lambda g_: yp[yp.index.map(yg) == g_]; es_ = pd.read_csv(S / 'opus_eski/cift.csv').set_index('saha')
GENC, YASLI = ['G1', 'G2'], ['G3', 'G4']; cift('ilk tur, özgün yön', 'kaldera–arazi', 'genç', G(io, GENC).P, G(io, GENC).C); cift('ilk tur, özgün yön', 'kaldera–arazi', 'yaşlı', G(io, YASLI).P, G(io, YASLI).C)
g1 = cift('ilk tur, dönüştürülmüş', 'kaldera–arazi', 'genç', G(ik_, GENC).P, G(ik_, GENC).C); y1 = cift('ilk tur, dönüştürülmüş', 'kaldera–arazi', 'yaşlı', G(ik_, YASLI).P, G(ik_, YASLI).C)
g2 = cift('yineleme', 'kaldera–arazi', 'genç', YG('genc').P, YG('genc').C); y2 = cift('yineleme', 'kaldera–arazi', 'yaşlı', YG('yasli').P, YG('yasli').C); cift('yineleme', 'kaldera–yanardağ', 'genç', YG('genc').P, YG('genc').V); cift('yineleme', 'kaldera–yanardağ', 'yaşlı', YG('yasli').P, YG('yasli').V)
g12 = cift('iki tur', 'kaldera–arazi', 'genç', np.r_[g1[0], g2[0]], np.r_[g1[1], g2[1]]); y12 = cift('iki tur', 'kaldera–arazi', 'yaşlı', np.r_[y1[0], y2[0]], np.r_[y1[1], y2[1]]); yd = YG('yasli'); yd = yd[~yd.index.isin(ek)]
cift('iki tur', 'yalnız veritabanı kalderaları', 'yaşlı', np.r_[G(ik_, YASLI).P, yd.P], np.r_[G(ik_, YASLI).C, yd.C]); cift('yaşlı kaldera–yaşlı yanardağ', 'bütün çiftler', 'yaşlı', es_.puan_P, es_.puan_E); db = es_[~es_.index.isin(ek)]
cift('yaşlı kaldera–yaşlı yanardağ', 'yalnız veritabanı kalderaları', 'yaşlı', db.puan_P, db.puan_E); cift('yaşlı kaldera–yaşlı yanardağ', 'kaldera 2,6–23 My', 'yaşlı', es_[es_.kaldera_ma < 23].puan_P, es_[es_.kaldera_ma < 23].puan_E)
cift('yaşlı kaldera–yaşlı yanardağ', 'kaldera 23–70 My', 'yaşlı', es_[es_.kaldera_ma >= 23].puan_P, es_[es_.kaldera_ma >= 23].puan_E); cift('yaşlı kaldera–yaşlı yanardağ', 'çukur yazılı yanardağlar çıkınca', 'yaşlı', es_[~es_.oyuk.astype(bool)].puan_P, es_[~es_.oyuk.astype(bool)].puan_E)
T3 = pd.DataFrame(T3); assert T3.n.tolist() == [37, 30, 37, 29, 20, 18, 21, 18, 57, 47, 41, 48, 42, 21, 27, 36] and T3.auc.round(2).tolist() == [.97, .77, .96, .72, .96, .71, .91, .58, .96, .71, .71, .59, .63, .74, .48, .63]


def fark(a, b):
    """Genç ve yaşlı grubun AUC farkı; çiftler korunarak her grup kendi içinde yeniden örneklenir."""
    rg = np.random.default_rng(7); v = [auc(a[0][i_], a[1][i_]) - auc(b[0][j_], b[1][j_]) for i_, j_ in ((rg.integers(0, len(a[0]), len(a[0])), rg.integers(0, len(b[0]), len(b[0]))) for _ in range(4000))]; return dict(fark=yv(auc(*a) - auc(*b)), aralik=ga(v))


R['kaldera'] = dict(auc_farki_genc_yasli={'ilk tur, dönüştürülmüş': fark(g1, y1), 'yineleme': fark(g2, y2), 'iki tur': fark(g12, y12)})
R['kaldera']['yineleme_hedefle_eslesme'] = {f'{g_}_{t}': [int(q_.isabet.astype(float).sum()), int(q_.isabet.notna().sum())] for (g_, t), q_ in yn.groupby(['grup', 'tur'])}
o = pd.read_csv(S / 'opus/ozet.csv'); o = o[(o.kol == 'O') & o.grup.isin(['Kuvaterner', 'Kuvaterner öncesi'])]; R['kaldera']['ilk_tur_merkez_siniri'] = {f'{r.grup}, {r.tol}': dict(n=int(r.n), kaldera=yv(r.isabet, 2), kontrol=yv(r.sans, 2), fark=yv(r.fark, 2), aralik=[yv(r.alt, 2), yv(r.ust, 2)]) for r in o.itertuples()}

# yer tanıma eşiği: 25, 50 ve 150 km (iki turun dönüştürülmüş pencereleri)
a = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); a['g'] = np.where(a.ma < 2.6, 'genc', 'yasli'); a = a.rename(columns={'kimliksiz': 'puan', 'kimliksiz_hata_km': 'hata_km'})[['saha', 'tur', 'g', 'puan', 'hata_km', 'ma']].assign(d=1)
h = pd.concat([a, yn.rename(columns={'grup': 'g'})[['saha', 'tur', 'g', 'puan', 'hata_km', 'ma']].assign(d=2)], ignore_index=True); h['s'] = h.d.astype(str) + h.saha; Pk, Ck = h[h.tur == 'P'].set_index('s'), h[h.tur == 'C'].set_index('s'); J = Pk.join(Ck, rsuffix='_k', how='inner'); R['kaldera']['tanima_esigi'] = {}
for km in (25, 50, 150):
    t = {f'{g_}_{tur}': [int((q_.hata_km <= km).sum()), len(q_)] for (g_, tur), q_ in h[h.tur.isin(['P', 'C'])].groupby(['g', 'tur'])}; Jd = J.dropna(subset=['puan', 'puan_k'])
    for g_ in ('genc', 'yasli'):
        q_ = Jd[(Jd.g == g_) & ~(Jd.hata_km <= km) & ~(Jd.hata_km_k <= km)]; pp, cc = q_.puan.values, q_.puan_k.values; t[f'{g_}_ikisi_de_taninmayan'] = dict(n=len(q_), auc=yv(auc(pp, cc)), aralik=[yv(v) for v in bs(len(q_), lambda i_: auc(pp[i_], cc[i_]))], ustun=int((pp > cc).sum()), esit=int((pp == cc).sum()))
    R['kaldera']['tanima_esigi'][f'{km} km'] = t
t = R['kaldera']['tanima_esigi']['150 km']; assert t['genc_P'] == [51, 58] and t['yasli_P'] == [17, 48] and t['yasli_ikisi_de_taninmayan']['n'] == 23 and round(t['yasli_ikisi_de_taninmayan']['auc'], 2) == .69

# yaş grubuna göre çap, pencere genişliği ve engebe; yaşın bunlara ek katkısı. engebe = [ln(yükseklik standart sapması + 5 m), ln(yerel kabartma + 5 m)] (sahalar.engebe)
eng = {o_['id']: o_['engebe'] for o_ in al(S / 'sahalar.json')} | {o_['id']: o_['engebe'] for o_ in al(S / 'yineleme_saha.json')}
w = pd.DataFrame([dict(s='1' + o_['saha'], D=o_['D'] / 1e3, w=o_['w'] / 1e3) for o_ in al(S / 'kimliksiz.json') if o_['tur'] == 'P' and o_['grup'] != 'Z'] + [dict(s='2' + o_['saha'], D=o_['D'] / 1e3, w=o_['w'] / 1e3) for o_ in al(S / 'yineleme_pencere.json') if o_['tur'] == 'P']).set_index('s')
kk = Pk.join(w).assign(e1=[eng[s_[1:]][0] for s_ in Pk.index], e2=[eng[s_[1:]][1] for s_ in Pk.index]); assert len(kk) == 106 and kk.D.notna().all() and kk.e1.notna().all()
R['kaldera']['yas_grubu_ozeti'] = {g_: dict(n=len(q_), cap_km=yv(q_.D.median(), 1), pencere_km=yv(q_.w.median(), 1), yukseklik_ss_m=yv(np.exp(q_.e1.median()) - 5, 0), yerel_kabartma_m=yv(np.exp(q_.e2.median()) - 5, 0), yas_My=yv(q_.ma.median(), 2)) for g_, q_ in kk.groupby('g')}
kr = kk.dropna(subset=['puan']).assign(yas=lambda t_: np.log10(t_.ma), t=lambda t_: (t_.hata_km <= 150).astype(float), lD=lambda t_: np.log10(t_.D), le=lambda t_: t_.e1 / np.log(10)); R['kaldera']['yas_regresyonu'] = dict(n=len(kr))
for ad, c in (('yas', ['yas']), ('yas_tanima', ['yas', 't']), ('yas_tanima_cap_engebe', ['yas', 't', 'lD', 'le'])):
    m_ = sm.OLS(kr.puan, sm.add_constant(kr[c])).fit(cov_type='HC3'); R['kaldera']['yas_regresyonu'][ad] = {v: dict(katsayi=yv(m_.params[v], 1), p=yv(m_.pvalues[v], 4)) for v in c} | dict(r2=yv(m_.rsquared, 2))
assert round(R['kaldera']['yas_regresyonu']['yas']['yas']['katsayi']) == -13 and round(R['kaldera']['yas_regresyonu']['yas_tanima']['yas']['katsayi']) == -8

# yaşlı kaldera – yaşlı yanardağ: yaşı birbirine yakın çiftler; pencere puanı ortalamaları
R['kaldera']['yakin_yasli_ciftler'] = {}
for ad, sinir in (('yaş oranı en çok 2', 2), ('yaş oranı en çok 1,5', 1.5)):
    q_ = es_[(es_.yas_orani <= sinir) & (es_.yas_orani >= 1 / sinir)]; pp, cc = q_.puan_P.values, q_.puan_E.values
    R['kaldera']['yakin_yasli_ciftler'][ad] = dict(n=len(q_), auc=yv(auc(pp, cc)), aralik=[yv(v) for v in bs(len(q_), lambda i_: auc(pp[i_], cc[i_]))], ustun=int((pp > cc).sum()), esit=int((pp == cc).sum()), ortanca_yas_kaldera=yv(q_.kaldera_ma.median(), 1), ortanca_yas_yanardag=yv(q_.yanardag_ma.median(), 1))
R['kaldera']['eski_kiyasta_ortalama_pencere_puani'] = dict(kaldera=yv(es_.puan_P.mean(), 1), yanardag=yv(es_.puan_E.mean(), 1))

# Kapadokya: en az üç görünümde eşleşme, öneri listesi daraltılınca
kp = pd.read_csv(S / 'opus_kimliksiz/kapadokya.csv').groupby(['tur', 'ad'], sort=False).agg(n=('puan', 'size'), puan=('puan', 'mean'), ortusme=('isabet', 'sum')).reset_index(); ras = kp[kp.tur == 'rastgele']; on = kp[(kp.tur == 'öneri') & ~kp.ad.isin(['Genç Acıgöl', 'Nevşehir–Acıgöl'])]; R['kapadokya'] = {}
for ad, cik_ in (('yedi yer', []), ('iki sayısal aday çıkınca', ['M001', 'M002']), ('Keçikalesi de çıkınca', ['M001', 'M002', 'Keçikalesi'])):
    q_ = on[~on.ad.isin(cik_)]; a_, b_ = int((q_.ortusme >= 3).sum()), int((ras.ortusme >= 3).sum()); R['kapadokya'][ad] = dict(oneri=[a_, len(q_)], rastgele=[b_, len(ras)], p=yv(fisher_exact([[a_, len(q_) - a_], [b_, len(ras) - b_]])[1], 4))
assert R['kapadokya']['yedi yer'] == dict(oneri=[5, 7], rastgele=[1, 18], p=.0022)
R['kapadokya']['pencere_puani'] = {r.ad: yv(r.puan, 1) for r in on.itertuples()}

CIK.mkdir(exist_ok=True); (CIK / 'ozet.json').write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding='utf8'); T3.to_csv(CIK / 'tablo3.csv', index=False, encoding='utf-8-sig'); t3.to_csv(CIK / 'kayit.csv', index=False, encoding='utf-8-sig'); TEN.to_csv(CIK / 'tur.csv', encoding='utf-8-sig')
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); print(json.dumps(R, indent=1, ensure_ascii=False)); print(T3.to_string(index=False)); print(TEN.to_string()); print(t3.head(4).T.to_string()); print(t3['Found'].value_counts().to_dict(), t3['Source'].value_counts().to_dict())
