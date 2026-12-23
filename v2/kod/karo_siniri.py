"""GEM-15 karo sınırları ve tarama işaretleri (23 Aralık 2026; sonradan yapılan denetim, protokolde yok).

Soru: tarama alanında GEM-15'in karo sınırlarında yükseklik basamağı var mı ve kayıtlarda olmayan işaretler bu çizgilere yığılıyor mu?
Adımlar: (1) altı karonun alana düşen kısmı asıl ızgarasından okunur, tarama kodunun sırasıyla birleştirilir, örtüşmelerde karolar
arası fark ölçülür; (2) bütün alanda ızgara çizgileri boyunca yerel eğilimden arındırılmış basamak aranır; (3) yerelde duran
Copernicus GLO-30 ile fark haritası çıkarılır; (4) tarama kodunun karo geçişinde bıraktığı sapma gerçek pencerelerde ölçülür;
(5) işaretlerin çizgilere uzaklığı ve işaretlenen yapıların iki modeldeki kabartması karşılaştırılır.
Çıktı: sonuc/karo_siniri/ (ozet.json, isaret_cizgi.csv, fark_glo30.png). Büyük ara ürün saklanmaz; karolar her çalıştırmada okunur."""
import itertools, json, warnings
import pandas as pd
from rasterio.windows import Window
from scipy.ndimage import binary_dilation, distance_transform_edt as edt, map_coordinates
from scipy.stats import binomtest, mannwhitneyu
from ortak import *
from atlas_15m import oku15
from kapadokya import B
warnings.filterwarnings('ignore')
CIKTI = SONUC / 'karo_siniri'; H, W = (B[3] - B[2]) // 15, (B[1] - B[0]) // 15; SIRA = [(37, 33), (37, 34), (37, 35), (38, 33), (38, 34), (38, 35)]
IZGARA = 30720                                   # karo kutularının köşeleri bu adımın katlarında (2048 hücre)
DIKIS = (4208640, 677500, 702000)                # ölçülen tek basamak: y ve x aralığı
yuv = lambda v, n=3: round(float(v), n)


def karolar():
    """Altı karonun alana düşen kısmı; tarama kodundaki gibi sonraki karo öncekinin üstüne yazar."""
    Z = np.full((H, W), np.nan, 'float32'); K = np.full((H, W), -1, 'int8'); T = []
    for i, (la, lo) in enumerate(SIRA):
        with rio.Env(**ENV), rio.open('/vsicurl/' + karo_url(la, lo)) as ds:
            b = ds.bounds; x0, x1, y0, y1 = max(b.left, B[0]), min(b.right, B[1]), max(b.bottom, B[2]), min(b.top, B[3])
            assert ds.crs.to_epsg() == 32636 and ds.res == (15, 15) and all(v % 15 == 0 for v in (x0, x1, y0, y1, b.left, b.top))
            a = ds.read(1, window=Window((x0 - b.left) // 15, (b.top - y1) // 15, (x1 - x0) // 15, (y1 - y0) // 15))
        r, c = int((B[3] - y1) // 15), int((x0 - B[0]) // 15); g = np.isfinite(a); T.append((a, r, c))
        Z[r:r + a.shape[0], c:c + a.shape[1]][g] = a[g]; K[r:r + a.shape[0], c:c + a.shape[1]][g] = i
    return Z, K, T


def ortusme(T):
    """İki karonun da geçerli olduğu hücrelerde yükseklik farkı."""
    n, enb, q = 0, 0., []
    for (a, ra, ca), (b, rb, cb) in itertools.combinations(T, 2):
        r0, r1, c0, c1 = max(ra, rb), min(ra + a.shape[0], rb + b.shape[0]), max(ca, cb), min(ca + a.shape[1], cb + b.shape[1])
        if r0 >= r1 or c0 >= c1: continue
        d = np.abs(b[r0 - rb:r1 - rb, c0 - cb:c1 - cb] - a[r0 - ra:r1 - ra, c0 - ca:c1 - ca]); d = d[np.isfinite(d)]
        if len(d): n += len(d); enb = max(enb, float(d.max())); q.append(float(np.percentile(d, 99.9)))
    return dict(hucre=n, km2=round(n * 225 / 1e6), en_buyuk_m=yuv(enb), yuzde_99_9_en_buyuk_m=yuv(max(q), 4))


def basamak(Z):
    """Komşu iki sütun arasındaki fark eksi iki yandaki farkların ortalaması: düz eğilimde sıfır, basamakta basamağın kendisi."""
    d = np.diff(Z, axis=1); return d[:, 1:-1] - .5 * (d[:, :-2] + d[:, 2:])


def cizgi_tara(Z):
    o = {}
    for e, s, par in (('x', basamak(Z), 504), ('y', basamak(Z.T.copy()), 540)):
        tam = np.nanmedian(s, axis=0); n = s.shape[0] // par
        M = np.stack([np.where(np.isfinite(s[i * par:(i + 1) * par]).mean(0) < .6, np.nan, np.nanmedian(s[i * par:(i + 1) * par], axis=0)) for i in range(n)])
        yer = lambda j: (B[0] + (j + 2) * 15) if e == 'x' else (B[3] - (j + 2) * 15)
        uc = np.maximum((M > .1).sum(0), (M < -.1).sum(0))          # aynı çizgide aynı işaretle 0,1 m'yi geçen parça sayısı
        o[e] = dict(cizgi=len(tam), tam_boy_en_buyuk_m=yuv(np.nanmax(np.abs(tam)), 4), tam_boy_en_buyuk_yer=int(yer(int(np.nanargmax(np.abs(tam))))),
                    parca_km=par * 15 / 1000, parca=int(np.isfinite(M).sum()), parca_buyuk_0_1=int((np.abs(M) > .1).sum()), parca_buyuk_0_25=int((np.abs(M) > .25).sum()),
                    parca_en_buyuk_m=yuv(np.nanmax(np.abs(M))), uc_parcada_suren=[dict(yer=int(yer(int(j))), parca=int(uc[j]), basamak_m=[yuv(v) for v in M[:, j] if abs(v) > .1]) for j in np.nonzero(uc >= 3)[0]])
    return o


def glo30(Z, K):
    """Yereldeki Copernicus GLO-30 paftalarıyla fark (30 m). 35°D–38°K'nın güneydoğusundaki pafta yerelde yok."""
    C = np.full((H // 2, W // 2), np.nan, 'float32'); t = from_origin(B[0], B[3], 30, 30)
    for la, lo in SIRA:
        f = V2.parent / f'data/cop_{lo}_{la}.tif'
        if f.exists():
            with rio.open(f) as ds: reproject(rio.band(ds, 1), C, dst_transform=t, dst_crs='EPSG:32636', dst_nodata=np.nan, init_dest_nodata=False, resampling=Resampling.bilinear)
    Z30 = np.nanmean(Z.reshape(H // 2, 2, W // 2, 2), axis=(1, 3)); D = Z30 - C; k = K[::2, ::2]; o = dict(glo30_bos_oran=yuv(np.isnan(C).mean()), fark_yuzdelik_1_50_99=[yuv(v, 2) for v in np.nanpercentile(D, [1, 50, 99])], gecis={})
    for a, b in ((3, 4), (4, 5), (0, 3), (1, 4), (0, 1)):          # geçişin iki yanında 2 km'lik şeritler
        ma, mb = (k == a) & (edt(k != b) * 30 <= 2000) & np.isfinite(D), (k == b) & (edt(k != a) * 30 <= 2000) & np.isfinite(D)
        o['gecis']['%d_%d | %d_%d' % (*SIRA[a], *SIRA[b])] = yuv(np.median(D[mb]) - np.median(D[ma]), 2)
    X, Y = B[0] + (np.arange(W // 2) + .5) * 30, B[3] - (np.arange(H // 2) + .5) * 30; xs = [B[0]] + list(range(-(-B[0] // IZGARA) * IZGARA, B[1], IZGARA)) + [B[1]]; ys = [B[2]] + list(range(-(-B[2] // IZGARA) * IZGARA, B[3], IZGARA)) + [B[3]]
    blok = [float(np.nanmedian(m)) for i in range(len(ys) - 1) for j in range(len(xs) - 1) if np.isfinite(m := D[(Y >= ys[i]) & (Y < ys[i + 1])][:, (X >= xs[j]) & (X < xs[j + 1])]).mean() > .5]
    o['blok_30_72km'] = dict(n=len(blok), en_kucuk=yuv(min(blok), 2), en_buyuk=yuv(max(blok), 2), ss=yuv(np.std(blok), 2))
    b = 16; h, w = D.shape[0] // b, D.shape[1] // b; Db = np.nanmedian(D[:h * b, :w * b].reshape(h, b, w, b).transpose(0, 2, 1, 3).reshape(h, w, b * b), axis=2)
    duz = lambda v: np.convolve(np.nan_to_num(v, nan=np.nanmedian(v)), np.ones(21) / 21, 'valid')       # yaklaşık 10 km
    o['profil_10km'] = {e: [yuv(duz(np.nanmedian(Db, axis=a)).min(), 2), yuv(duz(np.nanmedian(Db, axis=a)).max(), 2)] for e, a in (('dogu_bati', 0), ('kuzey_guney', 1))}
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    f, a = plt.subplots(figsize=(13, 8.6), dpi=100); im = a.imshow(Db, cmap='RdBu_r', vmin=-3, vmax=3, extent=[B[0] / 1000, (B[0] + w * b * 30) / 1000, (B[3] - h * b * 30) / 1000, B[3] / 1000], interpolation='nearest')
    plt.colorbar(im, ax=a, shrink=.7, label='GEM-15 − GLO-30, 480 m blok ortancası (m)'); a.set_xlabel('UTM 36N doğu (km)'); a.set_ylabel('kuzey (km)'); f.tight_layout(); f.savefig(CIKTI / 'fark_glo30.png'); plt.close(f)
    return o, Z30, C


def okuma_izi(Z, K, n_pencere=12, tohum=7):
    """Tarama penceresi asıl ızgaraya oturmadığı için çift doğrusal örnekleme, sonraki karonun veri kenarında bir hücrelik sapma bırakır."""
    G = np.isfinite(Z).astype('float32'); Z0 = np.nan_to_num(Z, nan=0); L = [o for o in json.loads((SONUC / 'volkan_pencere.json').read_text('utf8')) if o['w'] == 14000]; N = 1512
    def ic(o):
        k = K[max(int((B[3] - o['y'] - 7000) / 15), 0):int((B[3] - o['y'] + 7000) / 15), max(int((o['x'] - 7000 - B[0]) / 15), 0):int((o['x'] + 7000 - B[0]) / 15)]; return len(np.unique(k[k >= 0])) > 1
    cok = [o for o in L if ic(o)]; g = np.random.default_rng(tohum); sap, goz = [], []
    for o in [cok[i] for i in g.choice(len(cok), n_pencere, replace=False)]:
        n = round(o['w'] / 15); m = o['w'] / n; z = oku15(32636, o['x'], o['y'], o['w'], n)
        R, C = np.meshgrid((B[3] - (o['y'] + 7000 - (np.arange(n) + .5) * m)) / 15 - .5, (o['x'] - 7000 + (np.arange(n) + .5) * m - B[0]) / 15 - .5, indexing='ij')
        tam = map_coordinates(G, [R, C], order=1, mode='nearest') > .999; ref = np.where(np.isfinite(z) & tam, map_coordinates(Z0, [R, C], order=1, mode='nearest'), z).astype('float32')
        kk = K[np.clip(np.round(R).astype(int), 0, H - 1), np.clip(np.round(C).astype(int), 0, W - 1)]; ken = np.zeros_like(kk, bool)
        ken[:, 1:] |= (kk[:, 1:] != kk[:, :-1]) & (kk[:, 1:] >= 0) & (kk[:, :-1] >= 0); ken[1:] |= (kk[1:] != kk[:-1]) & (kk[1:] >= 0) & (kk[:-1] >= 0)
        d = np.abs(z - ref)[binary_dilation(ken, iterations=1) & tam]; sap += d[d > .05].tolist(); assert not np.isnan(z[binary_dilation(ken, iterations=3) & tam]).any()
        def gor(zz): zz = cv2.resize(np.where(su(zz), np.nan, zz).astype('float32'), (N, N), interpolation=cv2.INTER_CUBIC); return [ciz(zz, o['w'] / N, v).astype('int16') for v in ('height', 'local')]
        f = np.max([np.abs(a - b).max(axis=2) for a, b in zip(gor(z), gor(ref))], axis=0); goz.append((int(f.max()), int((f > 10).sum())))
    return dict(kucuk_pencere=len(L), karo_gecisi_iceren=len(cok), sinanan=n_pencere, sapan_hucre=len(sap), sapma_ortanca_m=yuv(np.median(sap), 2), sapma_yuzde_90_m=yuv(np.percentile(sap, 90), 2),
                sapma_en_buyuk_m=yuv(max(sap), 2), goruntu_farki_en_buyuk_255=max(a for a, _ in goz), goruntu_10_duzeyi_asan_piksel_en_cok=max(b for _, b in goz), goruntu_piksel=N * N)


def isaretler(K, Z30, C):
    P = pd.read_csv(SONUC / 'opus_volkan/isaret.csv'); Kd = pd.read_csv(SONUC / 'opus_volkan/duzeltilmis_kayit.csv'); P = P[P.puan >= 35].reset_index(drop=True); P['kayitli'] = P.index.isin({int(i) for i in Kd.isaret if i >= 0})
    h, w = H // 2, W // 2; X, Y = B[0] + (np.arange(w) + .5) * 30, B[3] - (np.arange(h) + .5) * 30; k = K[::2, ::2]; ken = np.zeros((h, w), bool)
    ken[:, 1:] |= (k[:, 1:] != k[:, :-1]) & (k[:, 1:] >= 0) & (k[:, :-1] >= 0); ken[1:] |= (k[1:] != k[:-1]) & (k[1:] >= 0) & (k[:-1] >= 0)
    lon, lat = cevir(32636, 4326).transform(*np.meshgrid(X, Y)); seg = np.zeros((h, w), bool); seg[int((B[3] - DIKIS[0]) / 30), int((DIKIS[1] - B[0]) / 30):int((DIKIS[2] - B[0]) / 30)] = True
    U = {'karo gecisi': edt(~ken) * 30, 'bir derece cizgileri': np.minimum(np.minimum(np.abs(lon - 34), np.abs(lon - 35)) * np.cos(np.radians(lat)) * 111320, np.abs(lat - 38) * 110950),
         '30,72 km izgara': np.minimum(np.abs((X + IZGARA / 2) % IZGARA - IZGARA / 2)[None, :], np.abs((Y + IZGARA / 2) % IZGARA - IZGARA / 2)[:, None]), 'olculen basamak': edt(~seg) * 30}
    ri, ci = ((B[3] - P.y) / 30).astype(int).clip(0, h - 1).values, ((P.x - B[0]) / 30).astype(int).clip(0, w - 1).values; ks = ~P.kayitli.values; sat = []
    for ad, u in U.items():
        d = u[ri, ci]
        for e in (500, 1000, 2000):
            pa = float((u <= e).mean()); a = int((d[ks] <= e).sum())
            sat.append(dict(cizgi=ad, uzaklik_m=e, alan_payi=yuv(pa, 4), kayitsiz=a, kayitsiz_n=int(ks.sum()), beklenen=yuv(pa * ks.sum(), 1), p_iki_yonlu=yuv(binomtest(a, int(ks.sum()), pa).pvalue), kayitli=int((d[~ks] <= e).sum()), kayitli_n=int((~ks).sum()),
                            ortanca_km_kayitsiz=yuv(np.median(d[ks]) / 1000, 1), ortanca_km_kayitli=yuv(np.median(d[~ks]) / 1000, 1), ortanca_km_alan=yuv(np.median(u) / 1000, 1), mann_whitney_p=yuv(mannwhitneyu(d[ks], d[~ks]).pvalue)))
    pd.DataFrame(sat).to_csv(CIKTI / 'isaret_cizgi.csv', index=False, encoding='utf-8-sig')
    # 35°D geçişine koşut, 4 km genişliğinde kaydırılmış şeritlerde kayıtsız işaret sayısı
    r = np.array([i for i in range(0, H, 200) if (K[i] == 5).any()]); xk = np.array([B[0] + 15 * np.argmax(K[i] == 5) for i in r]); a, b = np.polyfit(B[3] - 15 * r, xk, 1); Uk = P[ks]   # 38_35 karosunun batı kenarı
    say = lambda dx: int((np.abs(Uk.x - (a * Uk.y + b + dx)) <= 2000).sum()); kay = [d for d in range(-150000, 60000, 1000) if B[0] + 2000 < a * (B[2] + B[3]) / 2 + b + d < B[1] - 2000]; S_ = np.array([say(d) for d in kay])
    # işaretlenen yapının kabartması: GEM-15 ve GLO-30
    def kab(z, x, y, cap):
        rr = max(cap / 2, 150); k_ = int(np.ceil(1.5 * rr / 30)) + 1; r0, c0 = int((B[3] - y) / 30) - k_, int((x - B[0]) / 30) - k_
        if r0 < 0 or c0 < 0 or r0 + 2 * k_ + 1 > h or c0 + 2 * k_ + 1 > w: return np.nan
        p = z[r0:r0 + 2 * k_ + 1, c0:c0 + 2 * k_ + 1]; yy, xx = np.mgrid[0:2 * k_ + 1, 0:2 * k_ + 1]; u = np.hypot(yy - k_, xx - k_) * 30; i, o = p[u <= rr], p[(u > rr) & (u <= 1.5 * rr)]
        return float(np.nanpercentile(i, 98) - np.nanmedian(o)) if min(np.isfinite(i).mean(), np.isfinite(o).mean()) >= .9 else np.nan
    P['gem'] = [kab(Z30, r_.x, r_.y, r_.cap) for r_ in P.itertuples()]; P['glo'] = [kab(C, r_.x, r_.y, r_.cap) for r_ in P.itertuples()]; T = P.dropna(subset=['gem', 'glo'])
    kb = {ad: dict(n=len(t), kabartma_ortanca_gem=yuv(t.gem.median(), 0), kabartma_ortanca_glo=yuv(t.glo.median(), 0), fark_ortanca=yuv((t.gem - t.glo).median(), 1), fark_en_buyuk_mutlak=yuv((t.gem - t.glo).abs().max(), 1),
                  r=yuv(np.corrcoef(t.gem, t.glo)[0, 1], 4), glo_yarisindan_az=int((t.glo < .5 * t.gem).sum())) for ad, t in (('kayitsiz', T[~T.kayitli]), ('kayitli', T[T.kayitli]))}
    return dict(isaret=len(P), kayitsiz=int(ks.sum()), cizgi=sat, serit_35D=dict(geciste=say(0), kaydirilmis_serit=len(kay), ortanca=yuv(np.median(S_), 0), yuzde_90=yuv(np.percentile(S_, 90), 0), en_cok=int(S_.max()), gecis_kadar_ya_da_cok=int((S_ >= say(0)).sum())), kabartma=kb)


if __name__ == '__main__':
    CIKTI.mkdir(parents=True, exist_ok=True); Z, K, T = karolar(); O = dict(alan=B, karo=['%d_%d' % k for k in SIRA], kaynak_payi=[yuv((K == i).mean(), 4) for i in range(6)], ortusme=ortusme(T)); del T
    O['cizgi_boyunca_basamak'] = cizgi_tara(Z); g, Z30, C = glo30(Z, K); O['glo30'] = g; O['okuma_izi'] = okuma_izi(Z, K); O['isaret'] = isaretler(K, Z30, C)
    yaz(CIKTI / 'ozet.json', O); print(json.dumps({k: v for k, v in O.items() if k != 'isaret'}, ensure_ascii=False, indent=1)); print(json.dumps({k: v for k, v in O['isaret'].items() if k != 'cizgi'}, ensure_ascii=False, indent=1))
