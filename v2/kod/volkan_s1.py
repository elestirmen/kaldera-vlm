"""Sonradan: volkan taramasının, Uslular ve ark. 2021'in dergi ekindeki (Data-S1, data/papers/Uslular2021_DataS1/) gerçek koordinatlarla yinelenmesi.
Ek yalnız biçimi ölçülen koni ve kubbeleri içerir (265; makaledeki toplam 540), maar yoktur. Kural kilitli analizle aynıdır: puan ≥ 35, 500 m, bire bir.
Koordinatlar ED50'dir: arazi modelindeki tepeler yazılan yerin 25 m batısında, 175 m güneyindedir (datum()); makalenin şekli de öyledir.
Şekilden okunan noktalar önce ortak bacalarla Data-S1'e oturtulur, sonra hepsi WGS84'e çevrilir; Opus'un işaretleri bu ayarda kullanılmaz. İki liste sınanır: yalnız Data-S1 (seçilmiş, ölçülebilen bacalar) ve düzeltilmiş liste (Data-S1 + şekilden okunup Data-S1'de karşılığı olmayanlar; ekte maar bulunmadığı için şekildeki maar ve halkalar olduğu gibi kalır).
Çıktı sonuc/volkan_s1.csv, sonuc/opus_volkan/{s1_ozet,s1_kayit,duzeltilmis_kayit}.csv."""
import cv2, openpyxl, numpy as np, pandas as pd
from pyproj import Transformer
from analiz_volkan import V2, ESIK, TOL, B, olc, esle, tepe
from volkan_kapsam import icte
F = V2.parent / 'data/papers/Uslular2021_DataS1/1-s2.0-S0377027321001098-mmc3.xlsx'; C = V2 / 'sonuc/opus_volkan'; xy = lambda t: t[['x', 'y']].values.astype(float); ic = lambda t: t[t.x.between(B[0], B[1]) & t.y.between(B[2], B[3])].reset_index(drop=True)

ED = Transformer.from_crs(23036, 32636, always_xy=True)
def wgs(t): x, y = ED.transform(t.x.values, t.y.values); return t.assign(x_ed50=t.x, y_ed50=t.y, x=x, y=y)

def oku():
    w = openpyxl.load_workbook(F, data_only=True); L = []
    for s, tur, on in (('Measured Scoria Cones', 'koni', 'Cone'), ('Measured Lava Domes', 'dom', 'Dome')):
        R = list(w[s].iter_rows(values_only=True)); b = [str(c).strip() if c else '' for c in R[0]]; ix = lambda a: next(i for i, c in enumerate(b) if c.startswith(a))
        L += [dict(ad=r[ix('Hill Name')], alan=r[ix('Volcanic Field')], tur=tur, tip=r[ix('Volcano Type')], x=float(r[ix('Easting')]), y=float(r[ix('Northing')]), yas_ka=r[ix('Age_ka')], cap=float(r[ix(f'{on} Diameter (m)')]), yuk=float(r[ix(f'{on} Height')])) for r in R[2:] if r[ix('Easting')] is not None]
    return pd.DataFrame(L)

def datum(S):
    """Her bacanın yazılan (ED50) yeri çevresinde ±500 m'de çevreye göre yükseklik yüzeyi; ortalama yüzeyin en yükseği ortak kaymadır."""
    from atlas_veri import TIF
    z = TIF.read(1).astype('float32'); z[(z == TIF.nodata) | (z < -100) | (z > 5000)] = np.nan; z = np.where(np.isfinite(z), z, np.nanmedian(z)).astype('float32'); t = TIF.transform; g = np.arange(-500, 501, 25); DX, DY = np.meshgrid(g, g)
    def yuzey(r):
        X, Y = ((r.x_ed50 + DX - t.c) / t.a - .5).astype('float32'), ((r.y_ed50 + DY - t.f) / t.e - .5).astype('float32'); a, b = int(X.min()) - 90, int(Y.min()) - 90
        q = cv2.remap(cv2.GaussianBlur(z[b:int(Y.max()) + 90, a:int(X.max()) + 90], (0, 0), max(r.cap / 90, 2)), X - a, Y - b, cv2.INTER_LINEAR); return (q - q.mean()) / max(q.std(), 1)
    k = S[S.cap.between(250, 1300) & S.x.between(B[0] + 3000, B[1] - 3000) & S.y.between(B[2] + 3000, B[3] - 3000)]; U = np.array([yuzey(r) for r in k.itertuples()]); en = lambda M: (int(DX.flat[M.argmax()]), int(DY.flat[M.argmax()])); rg = np.random.default_rng(1)
    b = np.array([en(U[rg.integers(0, len(U), len(U))].mean(0)) for _ in range(1000)]); print('datum: arazide ortak kayma', en(U.mean(0)), '%95', np.percentile(b, [2.5, 97.5], 0).tolist(), 'baca', len(U), '| alanlara göre', {a: (int((k.alan == a).sum()), en(U[(k.alan == a).values].mean(0))) for a in k.alan.unique()}, '| ED50 farkı', np.median(k.x - k.x_ed50).round(), np.median(k.y - k.y_ed50).round())

def ga(P, K, T=None, n=4000):
    """10 km'lik bloklarla yeniden örnekleme; T verilirse Opus ile süzgecin bulunan oranı ve F1 farkı da döner."""
    h = lambda q: (q[:, 0] // 10000 * 1000 + q[:, 1] // 10000).astype(int); rg = np.random.default_rng(7); e = esle(P, K)[0]; X = [K, P, K[e[:, 1]]] + ([T, K[esle(T, K)[0][:, 1]]] if T is not None else []); u = np.unique(np.concatenate([h(q) for q in X]))
    s = np.array([[(h(q) == b).sum() for q in X] for b in u]); t = s[rg.integers(0, len(u), (n, len(u)))].sum(1); g = lambda v: str(np.percentile(v, [2.5, 97.5]).round(3)); r = dict(bulunan_ga=g(t[:, 2] / t[:, 0]), kayitli_ga=g(t[:, 2] / t[:, 1]), F1_ga=g(2 * t[:, 2] / (t[:, 0] + t[:, 1])))
    if T is not None: r['fark_bulunan_ga'] = g((t[:, 2] - t[:, 4]) / t[:, 0]); r['fark_F1_ga'] = g(2 * t[:, 2] / (t[:, 0] + t[:, 1]) - 2 * t[:, 4] / (t[:, 0] + t[:, 3]))
    return r

if __name__ == '__main__':
    pd.set_option('display.width', 250); S = oku(); Y = pd.read_csv(V2 / 'sonuc/volkan_kayit.csv'); kd = np.flatnonzero(Y.tur.isin(['koni', 'dom'])); e, u = esle(xy(S), xy(Y)[kd]); e[:, 1] = kd[e[:, 1]]; f = xy(Y)[e[:, 1]] - xy(S)[e[:, 0]]
    print('Data-S1', len(S), S.tur.value_counts().to_dict(), '| şekilden okunanla 500 m içinde', len(e), 'ortanca uzaklık', np.median(u).round(), '%90', np.percentile(u, 90).round(), 'kayma', np.median(f, 0).round(), 'tür aynı', round((S.tur.values[e[:, 0]] == Y.tur.values[e[:, 1]]).mean(), 3))
    q = u < 250; g = lambda t: np.c_[t.x / 1e5, t.y / 1e6, np.ones(len(t))]; M = np.linalg.lstsq(g(Y.iloc[e[q, 1]]), -f[q], rcond=None)[0]; yeni = g(Y) @ M; Y['x'], Y['y'] = Y.x + yeni[:, 0], Y.y + yeni[:, 1]   # şekil noktaları ortak bacalarla Data-S1'e oturtulur
    print('şekil -> Data-S1 ayarı: baca', q.sum(), 'ortanca', np.median(yeni, 0).round(), 'kalan uzaklık', np.median(np.hypot(*(xy(Y)[e[q, 1]] - xy(S)[e[q, 0]]).T)).round()); S, Y = wgs(S), wgs(Y); datum(S); S.to_csv(V2 / 'sonuc/volkan_s1.csv', index=False, encoding='utf-8-sig')
    m = np.ones(len(Y), bool); m[e[:, 1]] = False; L = pd.concat([S.assign(kaynak='S1'), Y[m].assign(kaynak='sekil')], ignore_index=True); A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); K1, K2 = ic(S), ic(L); K0 = ic(Y)
    T = tepe(); T = T[(T[:, 0] > B[0]) & (T[:, 0] < B[1]) & (T[:, 1] > B[2]) & (T[:, 1] < B[3])][:len(P)]; rg = np.random.default_rng(7); kay = [(r * np.cos(a), r * np.sin(a)) for a, r in zip(rg.uniform(0, 2 * np.pi, 1000), rg.uniform(2000, 4000, 1000))]; R = []
    for ad, K in (('Data-S1', K1), ('düzeltilmiş liste', K2)):
        k = xy(K); R.append(dict(liste=ad, olcu='Opus, puan ≥ 35, 500 m', **olc(xy(P), k), **ga(xy(P), k, T))); R.append(dict(liste=ad, olcu='koni süzgeci', **olc(T, k), **ga(T, k))); q = [olc(xy(P) + s, k) for s in kay]; R.append(dict(liste=ad, olcu='rastlantı: 2-4 km kaydırma', isaret=len(P), kayit=len(k), bulunan=np.mean([v['bulunan'] for v in q]), F1=np.mean([v['F1'] for v in q])))
        for tol in (300, 750): R.append(dict(liste=ad, olcu=f'uzaklık sınırı {tol} m', **olc(xy(P), k, tol)))
    R.append(dict(liste='şekilden okunan liste, yeri düzeltilmiş', olcu='Opus, puan ≥ 35, 500 m', **olc(xy(P), xy(K0)), **ga(xy(P), xy(K0))))
    R.append(dict(liste='Data-S1, datum düzeltilmeden', olcu='Opus, puan ≥ 35, 500 m', **olc(xy(P), ic(S.assign(x=S.x_ed50, y=S.y_ed50))[['x', 'y']].values)))
    eic = lambda t: icte(t[['x_ed50', 'y_ed50']].values.astype(float)); i = icte(np.c_[ED.transform(P.x.values, P.y.values, direction='INVERSE')]); R.append(dict(liste='düzeltilmiş liste', olcu='yalnız kaydın kapsadığı alan', **olc(xy(P)[i], xy(K2)[eic(K2)]), **ga(xy(P)[i], xy(K2)[eic(K2)])))
    R = pd.DataFrame(R); print(R.round(3).to_string(index=False)); R.round(4).to_csv(C / 's1_ozet.csv', index=False, encoding='utf-8-sig')
    e, u = esle(xy(P), xy(K1)); K1['bulundu'] = False; K1.loc[e[:, 1], 'bulundu'] = True; K1.loc[e[:, 1], 'uzak_m'] = u.round(); K1.loc[e[:, 1], 'opus_tur'] = P.tur.values[e[:, 0]]; K1.loc[e[:, 1], 'puan'] = P.puan.values[e[:, 0]]; K1.to_csv(C / 's1_kayit.csv', index=False, encoding='utf-8-sig'); al = lambda a: K1.groupby(a).bulundu.agg(['sum', 'count', 'mean']).round(2)
    print(al('tur')); print(al('alan')); print(al(pd.cut(K1.yuk, [0, 40, 80, 150, 500]))); print(al(pd.cut(K1.cap, [0, 450, 700, 1000, 3000]))); print(al(K1.tip.str.contains(r'\?'))); b = K1[K1.bulundu]; print(pd.crosstab(b.tur, b.opus_tur)); print('en yüksek kaçanlar'); print(K1[~K1.bulundu].nlargest(8, 'yuk')[['ad', 'alan', 'tur', 'x', 'y', 'cap', 'yuk']].round().to_string())
    e2, _ = esle(xy(P), xy(K2)); es = set(e2[:, 0]); K2['bulundu'] = False; K2.loc[e2[:, 1], 'bulundu'] = True; K2['isaret'] = -1; K2.loc[e2[:, 1], 'isaret'] = e2[:, 0]; K2.to_csv(C / 'duzeltilmis_kayit.csv', index=False, encoding='utf-8-sig'); m2 = K2[K2.isaret >= 0]; print('tür', pd.crosstab(m2.tur.values, P.tur.values[m2.isaret]).to_string()); print(K2.groupby('tur').bulundu.agg(['sum', 'count'])); print(K2.assign(kume=K2.kume.fillna(K2.alan)).groupby('kume').bulundu.agg(['sum', 'count', 'mean']).round(2)); D = np.hypot(m2.x.values - P.x.values[m2.isaret], m2.y.values - P.y.values[m2.isaret]); print('şekilden gelen eşleşmelerde ortanca uzaklık', np.median(D[m2.kaynak == 'sekil']).round()); print('düzeltilmiş listede kaynağa göre bulunan'); print(K2.groupby('kaynak').bulundu.agg(['sum', 'count', 'mean']).round(3)); y = P[P.kayit < 0].index; print('önce kayıtsız sanılan işaretlerden düzeltilmiş listede eşleşen', len([j for j in y if j in es]), '| eşleştikleri', [(K2.ad[b] if K2.kaynak[b] == 'S1' else 'şekil', K2.tur[b]) for a, b in e2 if P.kayit[a] < 0], '| önce eşleşip şimdi eşleşmeyen', len([j for j in P[P.kayit >= 0].index if j not in es])); print('Data-S1 içinde olup dikdörtgen dışında kalan', (~eic(K1)).sum())
