"""Volkan taramasının kayıtlarla karşılaştırması. python analiz_volkan.py [deneme]. Çıktılar sonuc/opus_volkan/."""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
import volkan
from kapadokya import B
V2 = volkan.V2; TOL, ESIK = 500, 35; al = lambda f: json.loads(f.read_text('utf8'))
KAYIT = pd.read_csv(V2 / 'sonuc/volkan_kayit.csv'); BUYUK = pd.read_csv(V2 / 'sonuc/volkan_buyuk.csv')

def isaretler(L, cik):
    """Bütün pencerelerin işaretleri UTM'ye çevrilir; aynı geçişte komşu pencerelerin örtüşmesinden gelen yinelemeler birleştirilir."""
    r = []
    for o in L:
        f = cik / f"yanit/V-{o['kod']}.json"; s = al(f)['sonuc'] if f.exists() else None
        for c in (s or {}).get('structures', []):
            x, y = volkan.utm_(o, c['x'], c['y']); r.append(dict(kod=o['kod'], gecis=o['gecis'], boy=o['boy'], w=o['w'], x=x, y=y, cap=c['diameter'] * o['w'] / volkan.N, tur=c['type'], puan=c['score'], kanit=c['evidence']))
    return pd.DataFrame(r)

def birles(d, oran=.35, taban=250):
    """Puanı yüksek olandan başlayarak, uzaklığı max(taban, oran × küçük çap) içinde kalan işaretler tek yapıya bağlanır."""
    d = d.sort_values(['puan', 'cap'], ascending=False, kind='stable').reset_index(drop=True); g = -np.ones(len(d), int); n = 0; X = d[['x', 'y']].values
    for i in range(len(d)):
        if g[i] >= 0: continue
        m = np.hypot(*(X - X[i]).T) <= np.maximum(taban, oran * np.minimum(d.cap, d.cap[i])); g[(g < 0) & m] = n; n += 1
    return d.assign(grup=g)

def tek_gecis(d): return birles(d).groupby('grup').agg(x=('x', 'first'), y=('y', 'first'), cap=('cap', 'first'), tur=('tur', 'first'), puan=('puan', 'max'), kanit=('kanit', 'first')).reset_index(drop=True)

def iki_gecis(a, b):
    """Yer puanı iki geçişin ortalaması; bir geçişte işaretlenmeyen yer o geçişten 0 alır."""
    t = birles(pd.concat([a.assign(g=1), b.assign(g=2)], ignore_index=True)); p = t.pivot_table(index='grup', columns='g', values='puan', aggfunc='max').reindex(columns=[1, 2]).fillna(0)
    u = t.groupby('grup').agg(x=('x', 'mean'), y=('y', 'mean'), cap=('cap', 'mean'), tur=('tur', 'first'), kanit=('kanit', 'first')); return u.assign(puan1=p[1], puan2=p[2], puan=(p[1] + p[2]) / 2).reset_index(drop=True)

def esle(P, K, tol=TOL):
    """Bire bir eşleme: önce eşleşen sayısı en çok, sonra toplam uzaklık en az."""
    if not len(P) or not len(K): return np.zeros((0, 2), int), np.zeros(0)
    d = cdist(P, K); i, j = linear_sum_assignment(np.where(d <= tol, d, 1e7)); s = d[i, j] <= tol; return np.c_[i[s], j[s]], d[i, j][s]

def olc(P, K, tol=TOL): e, u = esle(P, K, tol); n = len(e); r, p = n / max(len(K), 1), n / max(len(P), 1); return dict(isaret=len(P), kayit=len(K), eslesen=n, bulunan=r, kayitli=p, F1=2 * n / max(len(P) + len(K), 1), sapma_m=float(np.median(u)) if n else np.nan)

def tepe():
    """Sayısal kıyas: koni süzgeci. 200-900 m yarıçaplı halkalarda yamaçların merkezden dışa inme düzeni (tepe) ya da içe inme düzeni (çukur);
    eğimi %10'un altındaki yüzeyin ağırlığı düşer. Yerel en yüksekler güçlüden zayıfa sıralanır."""
    import cv2; from atlas_veri import TIF
    z = TIF.read(1).astype('float32'); z = np.where(z == TIF.nodata, np.nan, z) if TIF.nodata is not None else z; z = np.where(np.isfinite(z), z, np.nanmedian(z)); m = 30
    z = cv2.GaussianBlur(cv2.resize(z, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (0, 0), 1); gy, gx = np.gradient(z, m); e = np.hypot(gx, gy) + 1e-6; a = np.minimum(e / .1, 1); ux, uy = (-gx / e * a).astype('float32'), (-gy / e * a).astype('float32'); R = np.zeros_like(z)
    for r in (200, 300, 450, 650, 900):
        n = int(r / m); y, x = np.mgrid[-n:n + 1, -n:n + 1].astype('float32'); u = np.hypot(x, y); k = (u <= n) & (u >= .3 * n); C = cv2.filter2D(ux, -1, np.where(k, x / np.maximum(u, 1), 0) / k.sum()) + cv2.filter2D(uy, -1, np.where(k, y / np.maximum(u, 1), 0) / k.sum()); R = np.maximum(R, np.maximum(C, -C * .9))
    r, c = np.nonzero(R == cv2.dilate(R, np.ones((21, 21)))); i = np.argsort(-R[r, c]); T = TIF.transform; return np.c_[T.c + (c[i] + .5) * m, T.f - (r[i] + .5) * m]

if __name__ == '__main__':
    den = 'deneme' in sys.argv; cik = Path(sys.argv[2]) if 'sahte' in sys.argv else V2 / ('sonuc/opus_volkan_deneme' if den else 'sonuc/opus_volkan'); L = al(V2 / f"sonuc/volkan_{'deneme' if den else 'pencere'}.json"); d = isaretler(L, cik); pd.set_option('display.width', 220)
    if den:
        for w in (14000, 24000):
            for e in (20, 35, 50, 65):
                P, K = [], []; n = np.zeros(3)
                for o in L:
                    if o['w'] != w: continue
                    q = tek_gecis(d[d.kod == o['kod']]) if (d.kod == o['kod']).any() else pd.DataFrame(columns=['x', 'y', 'puan']); q = q[q.puan >= e]
                    ic = lambda t: t[(abs(t.x - o['x']) < w / 2 - 300) & (abs(t.y - o['y']) < w / 2 - 300)][['x', 'y']].values.astype(float); a = olc(ic(q), ic(KAYIT)); n += [a['isaret'], a['kayit'], a['eslesen']]
                    if e == 50: print('  ', o['kod'], w, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in a.items()})
                print(w, 'puan ≥', e, 'işaret', n[0], 'kayıt', n[1], 'eşleşen', n[2], 'bulunan', round(n[2] / n[1], 2), 'kayıtlı', round(n[2] / n[0], 2), 'F1', round(2 * n[2] / (n[0] + n[1]), 2))
        sys.exit()
    ic = lambda t: t[t.x.between(B[0], B[1]) & t.y.between(B[2], B[3])].reset_index(drop=True); xy = lambda t: t[['x', 'y']].values.astype(float); K = ic(KAYIT); s = d[d.boy == 'kucuk']
    G = {t: ic(tek_gecis(s[s.gecis == t])) for t in (1, 2)}; A = ic(iki_gecis(G[1], G[2])).sort_values('puan', ascending=False).reset_index(drop=True); P = A[A.puan >= ESIK].reset_index(drop=True)
    print('eksik yanıt', [o['kod'] for o in L if not (cik / f"yanit/V-{o['kod']}.json").exists() or not al(cik / f"yanit/V-{o['kod']}.json")['sonuc']], '| pencere', len(L), '| işaret', len(A), '| puan ≥ 35', len(P), '| kayıt', len(K))
    e, u = esle(xy(P), xy(K)); P['kayit'] = -1; P.loc[e[:, 0], 'kayit'] = e[:, 1]; P.loc[e[:, 0], 'uzak_m'] = u; K['bulundu'] = False; K.loc[e[:, 1], 'bulundu'] = True; rng = np.random.default_rng(7)
    T = tepe(); T = T[(T[:, 0] > B[0]) & (T[:, 0] < B[1]) & (T[:, 1] > B[2]) & (T[:, 1] < B[3])][:len(P)]; et, _ = esle(T, xy(K))
    blok = lambda X: (np.floor((X[:, 0] - B[0]) / 10000) * 100 + np.floor((X[:, 1] - B[2]) / 10000)).astype(int); bl = np.unique(np.r_[blok(xy(K)), blok(xy(P)), blok(T)]); say = lambda X, i=None: np.array([(blok(X if i is None else X[i]) == b).sum() for b in bl])
    nk, np_, ne, nt = say(xy(K)), say(xy(P)), say(xy(K), e[:, 1]), say(xy(K), et[:, 1]); J = rng.integers(0, len(bl), (4000, len(bl))); g = lambda v: np.percentile(v, [2.5, 97.5]).round(3); k_, p_, e_, t_ = (v[J].sum(1) for v in (nk, np_, ne, nt)); q_ = say(T)[J].sum(1)
    R = []
    def satir(ad, a, **k): R.append(dict(olcu=ad, **{x: (round(v, 3) if isinstance(v, float) else v) for x, v in a.items()}, **k))
    satir('ANA: iki geçiş, puan ≥ 35, 500 m', olc(xy(P), xy(K)), bulunan_ga=str(g(e_ / k_)), kayitli_ga=str(g(e_ / p_)), F1_ga=str(g(2 * e_ / (k_ + p_))))
    c = []
    for _ in range(1000): t, r = rng.uniform(0, 2 * np.pi), rng.uniform(2000, 4000); c.append(olc(xy(P) + [r * np.cos(t), r * np.sin(t)], xy(K))['F1'])
    satir('rastlantı: işaretler 2-4 km kaydırılınca', dict(F1=float(np.mean(c))), F1_ga=str(g(c))); satir('koni süzgeci, aynı sayıda işaret', olc(T, xy(K)), bulunan_ga=str(g(t_ / k_)), F1_ga=str(g(2 * t_ / (k_ + q_)))); satir('fark: Opus eksi süzgeç', dict(F1=float(2 * ne.sum() / (nk.sum() + np_.sum()) - 2 * nt.sum() / (nk.sum() + len(T)))), F1_ga=str(g(2 * e_ / (k_ + p_) - 2 * t_ / (k_ + q_))))
    for tol in (300, 750, 1000): satir(f'uzaklık sınırı {tol} m', olc(xy(P), xy(K), tol))
    for es in (20, 50, 65, 80): satir(f'puan ≥ {es}', olc(xy(A[A.puan >= es]), xy(K)))
    for t in (1, 2): satir(f'yalnız {t}. geçiş', olc(xy(G[t][G[t].puan >= ESIK]), xy(K)))
    satir('tekrar: 2. geçiş, 1. geçişe karşı', olc(xy(G[2][G[2].puan >= ESIK]), xy(G[1][G[1].puan >= ESIK])))
    for a in ('kume', 'tur'):
        for v, t in K.groupby(a): satir(f'{a} {v}', dict(kayit=len(t), eslesen=int(t.bulundu.sum()), bulunan=float(t.bulundu.mean())))
    R = pd.DataFrame(R); print(R.to_string(index=False)); m = P[P.kayit >= 0]; tk = K.tur.iloc[m.kayit].replace('halka', 'maar').values; tab = pd.crosstab(pd.Series(tk, name='kayıt'), pd.Series(m.tur.values, name='Opus')); print(tab)
    a = pd.Series(tk).map(dict(koni='scoria_cone', dom='lava_dome', maar='maar')).values; o = m.tur.values; po = (a == o).mean(); pe = sum((a == t).mean() * (o == t).mean() for t in set(a) | set(o)); print('tür uyumu', round(po, 3), 'kappa', round((po - pe) / (1 - pe), 3))
    P['en_yakin_kayit_m'] = cdist(xy(P), xy(K)).min(1).round(); y = P[P.kayit < 0]; print('kayıtsız işaret', len(y), '| iki geçişte de ≥ 35:', ((y.puan1 >= 35) & (y.puan2 >= 35)).sum())
    b = d[d.boy == 'buyuk']; H = pd.DataFrame(columns=['x', 'y', 'cap', 'tur', 'puan1', 'puan2', 'puan', 'kanit'], dtype=float) if not len(b) else iki_gecis(tek_gecis(b[b.gecis == 1]), tek_gecis(b[b.gecis == 2])); H = ic(H).sort_values('puan', ascending=False); V = ic(BUYUK); D = cdist(xy(V), xy(H[H.puan >= ESIK])) if len(H) else np.zeros((len(V), 0))
    V['en_yakin_km'] = (D.min(1) / 1000).round(1) if D.shape[1] else np.nan; e2, _ = esle(xy(H[H.puan >= ESIK]), xy(V), 5000); V['bulundu'] = False; V.loc[e2[:, 1], 'bulundu'] = True; print('büyük yapılar'); print(V.to_string(index=False)); print(H[['x', 'y', 'cap', 'tur', 'puan1', 'puan2', 'puan', 'kanit']].round(0).to_string(index=False))
    from pyproj import Transformer
    yer = []
    for f in (cik / 'yanit').glob('T-*.json'):
        o = next(o for o in L if o['kod'] == f.stem[2:]); q = al(f)['sonuc']; lo, la = Transformer.from_crs(32636, 4326, always_xy=True).transform(o['x'], o['y']); yer.append(dict(kod=o['kod'], yer=q['place'], ulke=q['country'], guven=q['confidence'], hata_km=round(111.2 * np.hypot(q['latitude'] - la, (q['longitude'] - lo) * np.cos(np.radians(la))))))
    yer = pd.DataFrame(yer, columns=['kod', 'yer', 'ulke', 'guven', 'hata_km']); print('yer sorusu', len(yer), '150 km içinde', (yer.hata_km <= 150).sum()); print(yer.to_string(index=False))
    for ad, t in (('yer', yer), ('ozet', R), ('isaret', A.merge(P[['x', 'y', 'kayit', 'uzak_m', 'en_yakin_kayit_m']], on=['x', 'y'], how='left')), ('kayit', K), ('buyuk_isaret', H), ('buyuk_kayit', V), ('tur', tab.reset_index())): t.round(3).to_csv(cik / f'{ad}.csv', index=False, encoding='utf-8-sig')
