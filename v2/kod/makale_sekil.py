"""Makalenin şekilleri; yalnız kayıtlı sonuç dosyalarını ve yerel arazi modelini (GEM-15, 15 m) okur, model çağrısı yapmaz.
Çıktı: cikti/figures_tr/ altında sekil1 ... sekil8 (PNG, 300 dpi).
--en: İngilizce etiketli dergi sürümü, cikti/figures_en/ altında Figure_1 ... Figure_8 (PNG, 320 dpi, 2304 piksel genişlik); 3 ve 6 ayrıca vektör PDF.
python makale_sekil.py [--en] [şekil numaraları; boşsa hepsi]"""
import json, sys, numpy as np, pandas as pd, cv2, rasterio, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Ellipse, Rectangle
from matplotlib.ticker import FuncFormatter
from pathlib import Path
from PIL import Image
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from analiz_volkan import V2, ESIK, B, esle, olc
from ortak import ciz
from volkan_kayit import KUME
import volkan

S = V2 / 'sonuc'; C = S / 'opus_volkan'; EN = '--en' in sys.argv; YAYIN = V2 / 'cikti' / ('figures_en' if EN else 'figures_tr')
INK, SOLUK, MAVI, TURUNCU, YESIL = '#1f1f1f', '#6b6b6b', '#257de0', '#f47230', '#00b894'      # ilk üç dizi rengi: renk körlüğü denetiminden geçen sıra
plt.rcParams.update({'font.family': 'Segoe UI', 'font.size': 8.5, 'axes.edgecolor': '#b5b5b5', 'axes.linewidth': .6, 'xtick.color': SOLUK, 'ytick.color': SOLUK, 'axes.labelcolor': INK, 'text.color': INK,
                     'axes.titlesize': 9, 'axes.titleweight': 'semibold', 'axes.titlelocation': 'left', 'legend.frameon': False, 'legend.fontsize': 7.8, 'savefig.dpi': 320 if EN else 300, 'savefig.facecolor': 'white', 'pdf.fonttype': 42})
TIF = rasterio.open(V2.parent / 'results/GEM15_DTM_UTM36N.tif'); WGS = Transformer.from_crs(32636, 4326, always_xy=True); UTM = Transformer.from_crs(4326, 32636, always_xy=True)
xy = lambda t: t[['x', 'y']].values.astype(float); tr = lambda v, n=1: f'{v:.{n}f}' if EN else f'{v:.{n}f}'.replace('.', ','); al = lambda f: json.loads(Path(f).read_text('utf8'))
virgul = FuncFormatter(lambda v, _: f'{v:g}' if EN else f'{v:g}'.replace('.', ',')); HALE = [pe.withStroke(linewidth=2.2, foreground='white')]
ALAN = dict(EVC='Erciyes', NAVC='Nevşehir-Acıgöl', DVC='Derinkuyu', HKVC='Hasandağ-Keçiboyduran', EMF='Eğrikuyu', KMF='Karapınar')
TUR = dict(scoria_cone='koni', lava_dome='kubbe', maar='maar', composite_volcano='bileşik yanardağ', caldera='kaldera', dome_complex='kubbe kümesi')
CEV = {'Cüruf konisi': 'Scoria cone', 'Lav kubbesi': 'Lava dome', 'Maar ve tüf halkası': 'Maar and tuff ring', 'Kaydın kapsadığı alan': 'Mapped volcanic field', 'Büyük volkan ({})': 'Large volcano ({})', 'İl merkezi': 'Provincial capital',
       '(a) Modele verilen yükseklik görüntüsü': '(a) Elevation image given to the model', '(b) Modele verilen yerel kabartma görüntüsü': '(b) Local-relief image given to the model', '(c) Modelin bu penceredeki işaretleri': '(c) Model predictions in this window',
       'puan': 'score', 'Tür ve puan': 'Type and score', '(d) Birleştirilmiş işaretlerin kayıtla eşlenmesi': '(d) Matching of merged predictions with the inventory', 'Kayıtla eşleşmeyen işaret ({})': 'Unmatched prediction ({})',
       'Kayıtlı, bulunamadı ({})': 'Inventoried, not detected ({})', 'Kayıtlı, bulundu ({})': 'Inventoried, detected ({})', 'Kaldera yaşı (milyon yıl)': 'Caldera age (Ma)', 'Kaldera': 'Caldera', 'İlk tur ({} çift)': 'First round ({} pairs)',
       'Arazi kontrolü': 'Terrain control', 'Yineleme ({} çift)': 'Replication ({} pairs)', 'rastlantı': 'chance', 'çift': 'pairs', 'AUC (%95 aralığı)': 'AUC (95% CI)', 'İlk tur': 'First round', 'Yineleme': 'Replication',
       "Kuvaterner'in başlangıcı\n(2,6 milyon yıl)": 'Base of the\nQuaternary (2.6 Ma)', 'Modelin pencere puanı (0-100)': "Model's window score (0-100)", 'Yaş grubuna göre ayırma gücü': 'Discrimination by age group', 'Kaldera yaşı\n(milyon yıl)': 'Caldera age\n(Ma)', 'Kaldera, ortanca': 'Caldera, median', 'Arazi kontrolü, ortanca': 'Terrain control, median',
       'Öteki yanardağlar': 'Other volcanoes', 'Kaynağında aşınma ya da\ngöçme çukuru bildirilenler': 'Erosional or collapse depression\nreported in the source', 'kaldera daha yüksek\n{} çift': 'caldera higher\n{} pairs',
       'yanardağ daha yüksek\n{} çift': 'volcano higher\n{} pairs', 'Yanardağın puanı': 'Score of the volcano', 'Kalderanın puanı': 'Score of the caldera', 'Şili': 'Chile', 'Modelin çizdiği yapı': 'Structure drawn by the model',
       'Yanardağın kayıtlı merkezi': 'Catalogued centre of the volcano', 'Kayıtlı işaret oranı': 'Match rate', 'Bulunma oranı': 'Detection rate', 'kullanılan\neşik': 'threshold\nused', 'Puan eşiği': 'Score threshold', 'Oran': 'Proportion',
       'Yükseklik (m)': 'Height (m)', 'Bulunma oranı (%)': 'Detection rate (%)', 'Taban çapı (m)': 'Basal diameter (m)', 'Bulunan cüruf konisi': 'Scoria cone detected', 'Bulunamayan alçak koni': 'Low cone missed',
       'Koni olarak adlandırılan lav kubbesi': 'Lava dome classified as a cone', 'Kayıtta olmayan işaret': 'Prediction absent from the inventory', 'Kayıt: {}, yükseklik {} m, taban çapı {} km': 'Inventory: {}, height {} m, basal diameter {} km',
       'cüruf konisi': 'scoria cone', 'lav kubbesi': 'lava dome', 'Kayıtta yok; jeoloji haritasında Üst Kretase gabrosu': 'Not in the inventory; Upper Cretaceous gabbro on the geological map', '\nModel: {}, {} puan': '\nModel: {}, score {}',
       '\nModel: işaret yok': '\nModel: no prediction', 'Modelin işareti (birleştirilmiş, verdiği çapla)': 'Model prediction (merged, with its predicted diameter)', 'Kayıttaki baca (ölçülen taban çapıyla)': 'Inventoried vent (with the measured basal diameter)',
       'Sayısal aday 1': 'Numerical candidate 1', 'Sayısal aday 2': 'Numerical candidate 2', 'Öneri (alınan çapla)': 'Proposed caldera (diameter used)', 'Rastgele yer': 'Random site',
       'Rastgele yer, penceresinde bir öneri çizilen': 'Random site, proposed caldera\nmatched in its window', 'Rastgele, öneri\nçizilmeyen ({} yer)': 'Random, no proposed\ncaldera matched ({} sites)', 'Rastgele, bir öneri\nçizilen ({} yer)': 'Random, proposed caldera\nmatched ({} sites)',
       'Puan': 'Score', 'Görünüm, yer tanınmadı': 'View, location not recognised', 'Görünüm, yer tanındı': 'View, location recognised', 'Dört görünümün ortalaması': 'Mean of the four views',
       'Hedefle örtüşen yapının puanı (ortalama)': 'Score of the structure overlapping the target (mean)', 'Rastgele yerin ortalaması': 'Mean of a random site',
       'Öneri çizilmeyen rastgele yerlerin aralığı, ortancası': 'Range and median of random sites with no proposed caldera matched'}          # --en: Türkçe etiket -> İngilizce
if EN: TUR = dict(scoria_cone='cone', lava_dome='dome', maar='maar', composite_volcano='composite volcano', caldera='caldera', dome_complex='dome complex')
T = (lambda s: CEV[s]) if EN else (lambda s: s); nk = lambda s: s.replace(',', '.') if EN else s          # etiket çevirisi (eksik anahtar hata verir); ondalık ayracı


def arazi(x0, x1, y0, y1, m):
    """Yerel arazi modelinden m metre aralıklı yükseklik (alan dışı ve boşluk NaN)."""
    n = (max(2, round((y1 - y0) / m)), max(2, round((x1 - x0) / m)))
    return TIF.read(1, window=from_bounds(x0, y0, x1, y1, TIF.transform), out_shape=n, resampling=Resampling.average if m > 15 else Resampling.bilinear, boundless=True, fill_value=np.nan).astype('float32')


def harita(a, x0, x1, y0, y1, m, renkli=False, abart=1., soluk=.72):
    """Zemin: modele verilen gösterimin aynısı (renkli) ya da gri gölgeleme; ışık sol üstten."""
    z = arazi(x0, x1, y0, y1, m)
    if renkli: im = ciz(z, m / abart, 'height').astype('float32'); a.imshow((255 - (255 - im) * soluk).astype('uint8'), extent=[x0, x1, y0, y1], interpolation='bilinear')
    else:
        q = np.where(np.isfinite(z), z, np.nanmedian(z)); gy, gx = np.gradient(cv2.GaussianBlur(q, (0, 0), .9), m / abart); g = (.92 + 1.03 * (gx + gy)) / np.sqrt(1 + 5 * (gx ** 2 + gy ** 2))
        a.imshow(np.clip(.86 + .5 * (g - .92), .52, 1.), cmap='gray', vmin=0, vmax=1, extent=[x0, x1, y0, y1], interpolation='bilinear')
    a.set(xlim=(x0, x1), ylim=(y0, y1)); a.set_aspect('equal')


def derece(a, x0, x1, y0, y1, adim=.5):
    """Kenarlara enlem ve boylam işaretleri (UTM ızgarasında kenar boyunca aranır)."""
    xs = np.linspace(x0, x1, 400); lo = np.array(WGS.transform(xs, np.full(400, y0)))[0]; ys = np.linspace(y0, y1, 400); la = np.array(WGS.transform(np.full(400, x0), ys))[1]
    L = np.arange(np.ceil(lo[0] / adim) * adim, lo[-1], adim); M = np.arange(np.ceil(la[0] / adim) * adim, la[-1], adim)
    a.set_xticks(np.interp(L, lo, xs)); a.set_xticklabels([f"{tr(v)}° {'E' if EN else 'D'}" for v in L]); a.set_yticks(np.interp(M, la, ys)); a.set_yticklabels([f"{tr(v)}° {'N' if EN else 'K'}" for v in M], rotation=90, va='center'); a.tick_params(length=2.5, labelsize=7.5)


def olcek(a, x, y, km, yazi=None, renk=INK):
    yuk = (a.get_ylim()[1] - a.get_ylim()[0]) * .018          # ters eksende de ekranda yukarı
    a.plot([x, x + km], [y, y], color=renk, lw=2.2, solid_capstyle='butt', zorder=7, path_effects=[pe.withStroke(linewidth=3.8, foreground='white')])
    a.text(x + km / 2, y + yuk, yazi, ha='center', va='bottom', fontsize=7.5, color=renk, path_effects=HALE, zorder=7)


def kuzey(a, x, y, boy, yon=(0, 1)):
    a.annotate('', (x + yon[0] * boy, y + yon[1] * boy), (x, y), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.1, mutation_scale=8, path_effects=[pe.withStroke(linewidth=2.6, foreground='white')]), zorder=7)
    a.text(x + yon[0] * boy * 1.32, y + yon[1] * boy * 1.32, 'N' if EN else 'K', ha='center', va='center', fontsize=7.5, fontweight='semibold', path_effects=HALE, zorder=7)


def kapsam(a, **k):
    """Kaydın kapsadığı alanlar: ön baskının haritasındaki kesikli dikdörtgenler."""
    T = pd.read_csv(S / 'volkan_kayit.csv'); G = np.linalg.lstsq(np.c_[T.px, T.py, np.ones(len(T))], T[['x', 'y']].values, rcond=None)[0]; R = {}
    for ad, (u, v, p, q) in KUME.items(): R[ad] = np.array([(u, v, 1), (p, v, 1), (p, q, 1), (u, q, 1), (u, v, 1)], float) @ G; a.plot(R[ad][:, 0], R[ad][:, 1], **k)
    return R


def buyuk(a, sapma, atla=(), **k):
    """Kayıt haritasındaki büyük volkanlar; sapma: adın simgeye göre yeri (dx, dy, hizalama[, kılavuz çizgisi])."""
    b = pd.read_csv(S / 'volkan_buyuk.csv'); b = b[b.x.between(B[0], B[1]) & b.y.between(B[2], B[3])]
    a.scatter(b.x, b.y, s=14, marker='^', c=INK, edgecolors='white', linewidths=.4, zorder=5)
    for r in b.itertuples():
        if r.ad in atla: continue
        dx, dy, ha, *cizgi = sapma.get(r.ad, (0, 2600, 'center'))
        if cizgi: a.plot([r.x, r.x + dx + (600 if ha == 'right' else -600)], [r.y, r.y + dy], color=INK, lw=.5, zorder=4)
        a.text(r.x + dx, r.y + dy, r.ad, ha=ha, va='center', path_effects=HALE, zorder=6, **k)
    return len(b)


def alan_adlari(a, R):
    """Kaydın alan adları, dikdörtgenlerin boş köşelerine."""
    yer = dict(EVC=(0, 900, 0, 900, 'left', 'bottom'), NAVC=(0, 0, 1, 700, 'left', 'bottom'), DVC=(1, -900, 0, 900, 'right', 'bottom'), HKVC=(0, -1000, 1, -400, 'right', 'top'), EMF=(1, -900, 1, -900, 'right', 'top'))     # köşe (0 = batı / güney), kayma (m), hizalama
    for ad, (u, dx, v, dy, ha, va) in yer.items():
        c = R[ad]; a.text([c[:, 0].min(), c[:, 0].max()][u] + dx, [c[:, 1].min(), c[:, 1].max()][v] + dy, ALAN[ad].replace('-K', '-\nK'), ha=ha, va=va, fontsize=7.6, fontstyle='italic', fontweight='semibold', linespacing=1.05, path_effects=HALE, zorder=6)


SAPMA = {'Acıgöl': (-1500, 2600, 'right'), 'Erdaş': (1700, -300, 'left'), 'Hasandağ': (-1600, 2400, 'right'), 'Keçikalesi': (-1300, 2200, 'right'), 'Keçiboyduran': (0, -2700, 'center'), 'Melendiz': (1700, -1500, 'left'), 'Çınarlı': (1700, 600, 'left'),
         'Tepeköy': (1700, -300, 'left'), 'Erkilet': (-1700, 600, 'right'), 'Hamurcu': (-1700, 300, 'right'), 'Seksenveren': (-1700, 0, 'right'), 'Tekkedağ': (-1700, -600, 'right'), 'Erciyes': (-800, -3000, 'center')}


CIZGI = ('Figure_3', 'Figure_6')          # --en: yalnız çizgi ve çubuktan oluşan şekiller; dergi çizgi çizimleri vektör ya da en az 1000 dpi istiyor
def kaydet(f, ad): ad = f'Figure_{ad[5]}' if EN else ad; YAYIN.mkdir(parents=True, exist_ok=True); f.savefig(YAYIN / f'{ad}.png'); ad in CIZGI and f.savefig(YAYIN / f'{ad}.pdf'); plt.close(f); print(ad, 'yazıldı')


def tarama_verisi():
    A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); K = pd.read_csv(C / 'duzeltilmis_kayit.csv'); e, _ = esle(xy(P), xy(K)); assert len(P) == 337 and len(K) == 357 and len(e) == 208 == int(K.bulundu.sum())
    P['kayit'] = -1; P.loc[e[:, 0], 'kayit'] = e[:, 1]; return A, P, K


def s1():
    """Çalışma alanı: kayıtlı bacalar, kaydın kapsadığı alanlar, büyük volkanlar."""
    f, a = plt.subplots(figsize=(7.2, 5.3)); harita(a, *B, 75, renkli=True, abart=2.4, soluk=.66); K = pd.read_csv(C / 'duzeltilmis_kayit.csv'); R = kapsam(a, color=INK, lw=.9, ls=(0, (5, 3)), zorder=3)
    for tur, ad, c, mk, s in ((['koni'], 'Cüruf konisi', MAVI, 'o', 12), (['dom'], 'Lav kubbesi', TURUNCU, 's', 11), (['maar', 'halka'], 'Maar ve tüf halkası', YESIL, 'D', 15)):
        k = K[K.tur.isin(tur)]; a.scatter(k.x, k.y, s=s, c=c, marker=mk, edgecolors='white', linewidths=.4, zorder=4, label=f'{T(ad)} ({len(k)})')
    alan_adlari(a, R); n = buyuk(a, {**SAPMA, 'Acıgöl': (-17000, 1500, 'right', True)}, atla=('Erciyes',), fontsize=7.2)
    for ad, lo, la, ha in (('Nevşehir', 34.714, 38.625, 'left'), ('Aksaray', 34.037, 38.369, 'left'), ('Kayseri', 35.483, 38.721, 'right'), ('Niğde', 34.683, 37.967, 'left')):
        x, y = UTM.transform(lo, la); a.scatter([x], [y], s=16, marker='s', c='white', edgecolors=INK, linewidths=.8, zorder=5); a.text(x + (1900 if ha == 'left' else -1900), y, ad, ha=ha, va='center', fontsize=7.4, color='#3a3a3a', path_effects=HALE, zorder=6)
    derece(a, *B); olcek(a, B[0] + 6000, B[2] + 5200, 20000, '20 km'); kuzey(a, B[1] - 7000, B[3] - 15500, 7000)
    h, l = a.get_legend_handles_labels(); h += [Line2D([], [], color=INK, lw=.9, ls=(0, (5, 3))), Line2D([], [], marker='^', color='none', mfc=INK, mec='white', ms=5), Line2D([], [], marker='s', color='none', mfc='white', mec=INK, ms=4.5)]; l += [T('Kaydın kapsadığı alan'), T('Büyük volkan ({})').format(n), T('İl merkezi')]
    f.legend(h, l, loc='lower center', ncol=3, columnspacing=2.2, handletextpad=.5, bbox_to_anchor=(.525, .0)); f.subplots_adjust(left=.055, right=.995, top=.995, bottom=.125); kaydet(f, 'sekil1_calisma_alani')


def yerlestir(kutular, x, y, r, w, h, N):
    """Etiket kutusu için çemberin çevresinde, görüntüden taşmayan ve öncekilerle (çemberler dahil) çakışmayan en yakın yer; ikinci çıktı kılavuz çizgisi gerekip gerekmediği."""
    for ek in (0, 45, 95, 150, 215):
        for ux, uy in ((0, -1), (0, 1), (1, 0), (-1, 0), (.71, -.71), (-.71, -.71), (.71, .71), (-.71, .71)):
            cx = float(np.clip(x + ux * (r + 8 + ek + w / 2 * abs(ux)), w / 2 + 6, N - w / 2 - 6)); cy = float(np.clip(y + uy * (r + 6 + ek + h / 2 * abs(uy)), h / 2 + 6, N - h / 2 - 6)); k = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            if not any(k[0] < q[2] and q[0] < k[2] and k[1] < q[3] and q[1] < k[3] for q in kutular): kutular.append(k); return cx, cy, ek > 0
    return x, y - r - h / 2 - 6, False


def s2(kod='V080'):
    """Yöntem: modele verilen iki görüntü, modelin işaretleri, kayıtla eşleme."""
    o = {p['kod']: p for p in al(S / 'volkan_pencere.json')}[kod]; y = al(C / f'yanit/V-{kod}.json')['sonuc']; N = volkan.N; A, P, K = tarama_verisi(); f, ax = plt.subplots(2, 2, figsize=(7.2, 7.5)); px = N / (o['w'] / 1000)
    c0 = np.array(volkan.utm_(o, N / 2, N / 2)); yon = max(((1, 0), (-1, 0), (0, 1), (0, -1)), key=lambda d: volkan.utm_(o, N / 2 + 100 * d[0], N / 2 + 100 * d[1])[1] - c0[1])       # görüntüde kuzeyin yönü
    for a, v, t in ((ax[0, 0], 'height', '(a) Modele verilen yükseklik görüntüsü'), (ax[0, 1], 'local', '(b) Modele verilen yerel kabartma görüntüsü'), (ax[1, 0], 'height', '(c) Modelin bu penceredeki işaretleri')):
        im = np.asarray(Image.open(V2 / f'veri/volkan/{kod}_{v}.jpg')).astype('float32'); a.imshow((255 - (255 - im) * (.5 if a is ax[1, 0] else 1)).astype('uint8')); a.set_title(T(t)); a.set(xticks=[], yticks=[], xlim=(0, N), ylim=(N, 0))
    olcek(ax[0, 0], 70, N - 70, 2 * px, '2 km'); kuzey(ax[0, 0], N - 110 - 95 * yon[0], 165 - 95 * yon[1], 95, yon); kutular = [(c['x'] - c['diameter'] / 2, c['y'] - c['diameter'] / 2, c['x'] + c['diameter'] / 2, c['y'] + c['diameter'] / 2) for c in y['structures']]
    for c in sorted(y['structures'], key=lambda c: -c['score']):
        guclu = c['score'] >= ESIK; yazi = f"{TUR[c['type']]} {c['score']}"; r = c['diameter'] / 2; ax[1, 0].add_patch(Circle((c['x'], c['y']), r, fill=False, ec=INK, lw=1.1 if guclu else .7, ls='-' if guclu else (0, (3, 2)), zorder=3))
        tx, ty, uzak = yerlestir(kutular, c['x'], c['y'], r, 23 * len(yazi), 44, N); ax[1, 0].text(tx, ty, yazi, ha='center', va='center', fontsize=6.6, path_effects=HALE, zorder=5)
        if uzak: d = np.hypot(tx - c['x'], ty - c['y']); ax[1, 0].plot([c['x'] + (tx - c['x']) * r / d, tx], [c['y'] + (ty - c['y']) * r / d, ty], color=INK, lw=.5, zorder=4)
    ax[1, 0].legend([Line2D([], [], color=INK, lw=1.1), Line2D([], [], color=INK, lw=.7, ls=(0, (3, 2)))], [f"{T('puan')} ≥ {ESIK}", f"{T('puan')} < {ESIK}"], loc='upper left', frameon=True, framealpha=.93, edgecolor='#cfcfcf', fontsize=7.2, borderpad=.5, title=T('Tür ve puan'), title_fontsize=7.2)
    a = ax[1, 1]; h = o['w'] / 2; x0, x1, y0, y1 = o['x'] - h, o['x'] + h, o['y'] - h, o['y'] + h; assert o['op'] == 0 and np.allclose(volkan.utm_(o, 0, 0), (x0, y1), atol=10) and np.allclose(volkan.utm_(o, N, N), (x1, y0), atol=10)       # yönelimi değişmemiş pencere: görüntü doğrudan haritadır
    gri = np.asarray(Image.open(V2 / f'veri/volkan/{kod}_height.jpg').convert('L')).astype('float32'); a.imshow(255 - (255 - gri) * .5, cmap='gray', vmin=0, vmax=255, extent=[x0, x1, y0, y1]); a.set(xlim=(x0, x1), ylim=(y0, y1)); a.set_aspect('equal'); a.set_title(T('(d) Birleştirilmiş işaretlerin kayıtla eşlenmesi')); a.set(xticks=[], yticks=[])
    ic = lambda t: t[t.x.between(x0, x1) & t.y.between(y0, y1)]; k = ic(K); p = ic(P[P.kayit < 0])
    a.scatter(p.x, p.y, s=34, marker='^', c=YESIL, edgecolors='white', linewidths=.7, zorder=4, label=T('Kayıtla eşleşmeyen işaret ({})').format(len(p))); a.scatter(k.x[~k.bulundu], k.y[~k.bulundu], s=30, marker='o', facecolors='white', edgecolors=TURUNCU, linewidths=1.5, zorder=4, label=T('Kayıtlı, bulunamadı ({})').format(int((~k.bulundu).sum())))
    a.scatter(k.x[k.bulundu], k.y[k.bulundu], s=30, marker='o', c=MAVI, edgecolors='white', linewidths=.7, zorder=5, label=T('Kayıtlı, bulundu ({})').format(int(k.bulundu.sum())))
    hh, ll = a.get_legend_handles_labels(); a.legend(hh[::-1], ll[::-1], loc='upper left', frameon=True, framealpha=.93, edgecolor='#cfcfcf', fontsize=7.2, borderpad=.5)
    f.subplots_adjust(left=.01, right=.99, top=.965, bottom=.01, wspace=.03, hspace=.085); kaydet(f, 'sekil2_yontem'); print('  pencere', kod, 'geçiş', o['gecis'], 'yönelim', o['op'], 'merkez', round(o['x']), round(o['y']), 'işaret', len(y['structures']), 'eşik üstü', sum(c['score'] >= ESIK for c in y['structures']), 'kayıt', len(k), 'bulunan', int(k.bulundu.sum()), 'kayıtsız', len(p))


def s3():
    """Dönüştürülmüş pencerelerde kaldera ve arazi kontrolü puanları (yaşa göre; ilk tur ve yineleme ayrı panelde, kalın çizgi yaş grubunun ortancası) ve yaş grubuna göre AUC. Yaş grupları protokollerdekiyle aynı: ilk turda dört, yinelemede iki."""
    k = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); y = pd.read_csv(S / 'opus_yineleme/puan.csv'); KOYU, LACI, GRI, ACIK = '#3d4650', '#0f4f9e', '#858585', '#8dbbee'
    t = [d[d.tur.isin(['P', 'C'])].pivot(index='saha', columns='tur', values=s).join(d[d.tur == 'P'].set_index('saha').ma).dropna() for d, s in ((k, 'kimliksiz'), (y, 'puan'))]
    o = pd.read_csv(S / 'opus_kimliksiz/ozet.csv'); o = o[(o.kume == 'bütün çiftler') & (o.kol == 'kimliksiz')].set_index('grup'); z = pd.read_csv(S / 'opus_yineleme/ozet.csv'); z = z[(z.kume == 'yeni') & (z.kiyas == 'C')].set_index('grup')
    GR = [[(o.loc['G1'], '< 0,1', 0, .1), (o.loc['G2'], '0,1-2,6', .1, 2.6), (o.loc['G3'], '2,6-23', 2.6, 23), (o.loc['G4'], '23-70', 23, 70)], [(z.loc['genc'], '< 2,6', 0, 2.6), (z.loc['yasli'], '2,6-70', 2.6, 70)]]
    f = plt.figure(figsize=(7.2, 3.45)); ax = [f.add_axes(r) for r in ((.066, .215, .268, .6), (.36, .215, .268, .6), (.778, .215, .165, .6))]; X0, X1 = 1.6e-4, 88
    for a, q, g, ad, h in zip(ax, t, GR, ('İlk tur ({} çift)', 'Yineleme ({} çift)'), 'ab'):
        a.scatter(q.ma, q.C, s=10, facecolors='none', edgecolors='#a3a3a3', linewidths=.7, zorder=2); a.scatter(q.ma, q.P, s=17, c=ACIK, edgecolors='white', linewidths=.4, zorder=3)
        for r, e, alt, ust in g:
            m = q[(q.ma >= alt) & (q.ma < ust)]; assert len(m) == int(r.n), (ad, e, len(m), r.n); x = [max(alt, X0), ust]          # çizgi tam olarak yaş grubunun sınırlarında başlar ve biter; en genç grubun alt sınırı yok, eksenin başından başlar
            for s, col, w in (('C', GRI, 2.2), ('P', LACI, 2.8)): a.plot(x, [m[s].median()] * 2, color=col, lw=w, solid_capstyle='butt', zorder=5)
            if alt not in (0, 2.6): a.axvline(alt, color='#dcdcdc', lw=.8, zorder=0)          # yaş gruplarının öteki sınırları
            print('  ortanca', ad.split(' (')[0], e, 'kaldera', m.P.median(), 'arazi', m.C.median(), 'çift', len(m))
        a.axvline(2.6, color=SOLUK, lw=.9, ls=(0, (4, 3)), zorder=0); a.text(2.6, 105.5, T("Kuvaterner'in başlangıcı\n(2,6 milyon yıl)"), ha='center', va='bottom', fontsize=7.2, linespacing=1.05)
        a.set_xscale('log'); a.set(xlim=(X0, X1), ylim=(-2, 104), xlabel=T('Kaldera yaşı (milyon yıl)')); X = ['0,001', '0,01', '0,1', '2,6'] + (['23'] if len(g) == 4 else []) + ['70']; a.set_xticks([float(v.replace(',', '.')) for v in X]); a.set_xticklabels([nk(v) for v in X], fontsize=7.8); a.set_xticks([1, 10], minor=True); a.set_xticklabels([], minor=True); a.set_title(f'({h}) ' + T(ad).format(len(q)), pad=25)
    ax[0].set_ylabel(T('Modelin pencere puanı (0-100)')); ax[1].set_yticklabels([]); a = ax[2]; R = [(yy, r, e) for yy, (r, e, *_) in zip((0, 1, 2, 3, 4.7, 5.7), GR[0] + GR[1])]
    a.axvline(.5, color='#9a9a9a', lw=.8, zorder=1); a.text(.5, -.72, T('rastlantı'), ha='center', va='bottom', fontsize=7.2, color=SOLUK)
    for i, r, e in R: a.errorbar(r.auc, i, xerr=[[r.auc - r.auc_alt], [r.auc_ust - r.auc]], fmt='o', color=KOYU, ms=4.2, elinewidth=1.3, capsize=3.2, capthick=1.3, clip_on=False, zorder=3); a.text(1.055, i, tr(r.auc, 2), va='center', ha='left', fontsize=7.6)
    a.set_yticks([r[0] for r in R]); a.set_yticklabels([f"{nk(e)}\n{int(r.n)} {T('çift')}" for _, r, e in R], fontsize=7.2, color=INK); a.set(xlim=(.4, 1.03), ylim=(6.35, -.6), xlabel=T('AUC (%95 aralığı)')); a.xaxis.set_major_formatter(virgul); a.set_xticks([.5, .75, 1.]); a.tick_params(axis='y', length=0); a.set_title('(c) ' + T('Yaş grubuna göre ayırma gücü'), pad=25, x=-.66); a.text(-.055, -.72, T('Kaldera yaşı\n(milyon yıl)'), transform=a.get_yaxis_transform(), ha='right', va='bottom', fontsize=7.2, color=SOLUK, linespacing=1.05)
    for yy, ad in ((1.5, 'İlk tur'), (5.2, 'Yineleme')): a.text(-.6, yy, T(ad), transform=a.get_yaxis_transform(), rotation=90, ha='center', va='center', fontsize=7.6, fontweight='semibold')
    for b in ax:
        for s in ('top', 'right'): b.spines[s].set_visible(False)
    a.spines['left'].set_visible(False); isaret = lambda **kw: Line2D([], [], **kw)
    f.legend([isaret(marker='o', color='none', mfc=ACIK, mec='white', ms=5), isaret(color=LACI, lw=2.8), isaret(marker='o', color='none', mfc='none', mec='#a3a3a3', ms=4), isaret(color=GRI, lw=2.2)], [T(s) for s in ('Kaldera', 'Kaldera, ortanca', 'Arazi kontrolü', 'Arazi kontrolü, ortanca')], loc='lower left', bbox_to_anchor=(.055, .0), ncol=4, columnspacing=1.5, handletextpad=.5, handlelength=1.4)
    kaydet(f, 'sekil3_kaldera_arazi'); print('  AUC', {(int(r.n), e): (round(float(r.auc), 3), round(float(r.auc_alt), 3), round(float(r.auc_ust), 3)) for _, r, e in R})


def s4(kod='E139'):
    """Yaşlı kaldera ve eşlendiği yaşlı yanardağ: çift puanları ve aşınma çukuru örneği."""
    c = pd.read_csv(S / 'opus_eski/cift.csv'); f, ax = plt.subplots(1, 2, figsize=(7.2, 4.0)); a = ax[0]; a.plot([0, 100], [0, 100], color='#9a9a9a', lw=.8, zorder=1); ust, alt = int((c.puan_P > c.puan_E).sum()), int((c.puan_P < c.puan_E).sum()); assert (ust, alt) == (29, 19)
    for oy, col, mk, ad in ((False, MAVI, 'o', 'Öteki yanardağlar'), (True, TURUNCU, 's', 'Kaynağında aşınma ya da\ngöçme çukuru bildirilenler')): q = c[c.oyuk == oy]; a.scatter(q.puan_E, q.puan_P, s=24, c=col, marker=mk, edgecolors='white', linewidths=.6, zorder=3, label=f'{T(ad)} ({len(q)})')
    a.text(4, 95, T('kaldera daha yüksek\n{} çift').format(ust), ha='left', va='top', fontsize=7.6, color=SOLUK); a.text(96, 5, T('yanardağ daha yüksek\n{} çift').format(alt), ha='right', va='bottom', fontsize=7.6, color=SOLUK)
    m = c[c.yanardag.str.startswith('Mamuta')].iloc[0]; a.annotate('Mamuta', (m.puan_E, m.puan_P), (m.puan_E - 13, m.puan_P + 9), fontsize=7.6, ha='center', arrowprops=dict(arrowstyle='-', color=INK, lw=.6, shrinkB=3))
    a.set(xlim=(0, 100), ylim=(0, 100), xlabel=T('Yanardağın puanı'), ylabel=T('Kalderanın puanı')); a.set_aspect('equal'); a.set_title('(a)'); a.legend(loc='upper left', bbox_to_anchor=(-.02, -.16), ncol=2, columnspacing=1.4, handletextpad=.3)
    for s in ('top', 'right'): a.spines[s].set_visible(False)
    o = {p['kod']: p for p in al(S / 'eski_pencere.json')}[kod]; k = al(S / f'opus_eski/yanit/D-{kod}.json')['sonuc']['candidates'][0]; N = 1512; a = ax[1]; a.imshow(Image.open(V2 / f'veri/eski/goruntu/{kod}_height.jpg')); a.set(xticks=[], yticks=[], xlim=(0, N), ylim=(N, 0))
    a.add_patch(Ellipse((k['x'], k['y']), k['major'], k['minor'], angle=k['angle'], fill=False, ec='white', lw=2.6, zorder=3)); a.add_patch(Ellipse((k['x'], k['y']), k['major'], k['minor'], angle=k['angle'], fill=False, ec=INK, lw=1.2, zorder=4))
    a.plot(o['px'], o['py'], '+', color=INK, ms=9, mew=1.6, zorder=5, path_effects=[pe.withStroke(linewidth=3.2, foreground='white')]); px = N / (o['w'] / 1000); olcek(a, 70, N - 75, 10 * px, '10 km'); a.set_title(f"(b) {o['ad'].split(' (')[0]} ({T('Şili')})")
    a.legend([Line2D([], [], color=INK, lw=1.2), Line2D([], [], marker='+', color='none', mec=INK, ms=7, mew=1.4)], [T('Modelin çizdiği yapı'), T('Yanardağın kayıtlı merkezi')], loc='upper left', bbox_to_anchor=(-.02, -.16), ncol=1 if EN else 2, columnspacing=1.2, handletextpad=.4)
    f.subplots_adjust(left=.075, right=.985, top=.94, bottom=.245, wspace=.2); kaydet(f, 'sekil4_yasli_kaldera_yanardag')
    print('  ', o['ad'], 'görünüm', o['gor'], 'pencere km', round(o['w'] / 1000, 1), 'çizilen yapı km', round(float(np.sqrt(k['major'] * k['minor'])) / px, 1), 'merkeze km', round(float(np.hypot(k['x'] - o['px'], k['y'] - o['py'])) / px, 1), '|', k['form'], '|', k['evidence'])


def s5():
    """Tarama haritası: bulunan, bulunamayan ve kayıtla eşleşmeyen işaretler."""
    A, P, K = tarama_verisi(); f, a = plt.subplots(figsize=(7.2, 5.3)); harita(a, *B, 75, abart=2.2); R = kapsam(a, color=INK, lw=.9, ls=(0, (5, 3)), zorder=2); y = P[P.kayit < 0]
    a.scatter(y.x, y.y, s=17, marker='^', c=YESIL, edgecolors='white', linewidths=.45, zorder=3, label=T('Kayıtla eşleşmeyen işaret ({})').format(len(y))); a.scatter(K.x[~K.bulundu], K.y[~K.bulundu], s=12, marker='o', facecolors='white', edgecolors=TURUNCU, linewidths=1.0, zorder=4, label=T('Kayıtlı, bulunamadı ({})').format(int((~K.bulundu).sum())))
    a.scatter(K.x[K.bulundu], K.y[K.bulundu], s=14, marker='o', c=MAVI, edgecolors='white', linewidths=.4, zorder=5, label=T('Kayıtlı, bulundu ({})').format(int(K.bulundu.sum()))); alan_adlari(a, R); n = buyuk(a, {**SAPMA, 'Acıgöl': (-17000, 1500, 'right', True)}, atla=('Erciyes',), fontsize=7.2)
    derece(a, *B); olcek(a, B[0] + 6000, B[2] + 5200, 20000, '20 km'); kuzey(a, B[1] - 7000, B[3] - 15500, 7000); h, l = a.get_legend_handles_labels(); h = h[::-1] + [Line2D([], [], color=INK, lw=.9, ls=(0, (5, 3))), Line2D([], [], marker='^', color='none', mfc=INK, mec='white', ms=5)]; l = l[::-1] + [T('Kaydın kapsadığı alan'), T('Büyük volkan ({})').format(n)]
    f.legend(h, l, loc='lower center', ncol=3, columnspacing=2.2, handletextpad=.5, bbox_to_anchor=(.525, .0)); f.subplots_adjust(left=.055, right=.995, top=.995, bottom=.125); kaydet(f, 'sekil5_tarama_haritasi')


def s6():
    """Puan eşiğine göre uyum; ölçülmüş bacalarda yüksekliğe ve taban çapına göre bulunma oranı. (a)'da renk kullanılmaz: mavi ve turuncu (b)'de türü gösterir."""
    A, P, K = tarama_verisi(); K1 = pd.read_csv(C / 's1_kayit.csv'); assert len(K1) == 193 and int(K1.bulundu.sum()) == 147; f, ax = plt.subplots(1, 3, figsize=(7.2, 2.8), gridspec_kw=dict(width_ratios=[1.2, 1.1, 1.2])); KOYU = '#3d4650'
    E = np.arange(20, 91, 5); q = pd.DataFrame([olc(xy(A[A.puan >= e]), xy(K)) for e in E], index=E); a = ax[0]; assert abs(q.F1[35] - .599) < 1e-3
    for s, ls, lw in (('kayitli', (0, (5, 2)), 1.5), ('bulunan', (0, (1.2, 1.6)), 1.7), ('F1', '-', 1.9)): a.plot(E, q[s], color=KOYU if s != 'F1' else INK, lw=lw, ls=ls, zorder=3)
    for yazi, x, yy, ha in (('Kayıtlı işaret oranı', 68, .935, 'right'), ('F1', 73, .49, 'left'), ('Bulunma oranı', 89, .035, 'right')): a.text(x, yy, yazi if yazi == 'F1' else T(yazi), fontsize=7.5, ha=ha, va='center', path_effects=HALE, zorder=4)
    a.axvline(ESIK, color='#9a9a9a', lw=.8, zorder=1); a.text(ESIK + 1.5, .035, T('kullanılan\neşik'), fontsize=7.2, color=SOLUK, va='bottom', ha='left', linespacing=1.05); a.set(xlim=(20, 90), ylim=(0, 1), xlabel=T('Puan eşiği'), ylabel=T('Oran')); a.yaxis.set_major_formatter(virgul); a.set_title('(a)')
    a = ax[1]; S1 = ((0, 40, '≤ 40'), (40, 80, '40-80'), (80, 1000, '> 80'))
    for j, (tur, ad, c) in enumerate((('koni', 'Cüruf konisi', MAVI), ('dom', 'Lav kubbesi', TURUNCU))):
        for i, (u, v, _) in enumerate(S1):
            g = K1[(K1.tur == tur) & (K1.yuk > u) & (K1.yuk <= v)]; b, n = int(g.bulundu.sum()), len(g); x = i + (j - .5) * .4; a.bar(x, 100 * b / n, width=.36, color=c, zorder=2, label=T(ad) if i == 0 else None); a.text(x, 100 * b / n + 2, f'{b}/{n}', ha='center', va='bottom', fontsize=6.8)
    a.set_xticks(range(3)); a.set_xticklabels([s[2] for s in S1]); a.set(ylim=(0, 124), xlabel=T('Yükseklik (m)'), ylabel=T('Bulunma oranı (%)')); a.set_yticks([0, 25, 50, 75, 100]); a.set_title('(b)'); a.legend(loc='upper left', bbox_to_anchor=(-.02, 1.03), handlelength=1.1, handletextpad=.4, borderaxespad=.2, fontsize=7.2, labelspacing=.25)
    a = ax[2]; S2 = ((0, 450, '≤ 450'), (450, 700, '450-700'), (700, 1000, '700-1000'), (1000, 5000, '> 1000'))
    for i, (u, v, _) in enumerate(S2): g = K1[(K1.cap > u) & (K1.cap <= v)]; b, n = int(g.bulundu.sum()), len(g); a.bar(i, 100 * b / n, width=.6, color='#7f8a94', zorder=2); a.text(i, 100 * b / n + 2, f'{b}/{n}', ha='center', va='bottom', fontsize=6.8)
    a.set_xticks(range(4)); a.set_xticklabels([s[2] for s in S2], fontsize=7); a.set(ylim=(0, 124), xlabel=T('Taban çapı (m)')); a.set_yticks([0, 25, 50, 75, 100]); a.set_title('(c)')
    for b in ax:
        for s in ('top', 'right'): b.spines[s].set_visible(False)
        b.grid(axis='y', color='#ececec', lw=.6); b.set_axisbelow(True)
    f.subplots_adjust(left=.07, right=.995, top=.915, bottom=.165, wspace=.34); kaydet(f, 'sekil6_bulunma_orani'); print(q[['isaret', 'eslesen', 'bulunan', 'kayitli', 'F1']].round(3).loc[[20, 35, 50, 65, 80]].to_string())


def s7(ornek=None):
    """Örnek yapılar: modele verilen gösterimle, kuzey yukarı."""
    A, P, K = tarama_verisi(); K1 = pd.read_csv(C / 's1_kayit.csv').set_index('ad'); f, ax = plt.subplots(2, 2, figsize=(7.2, 7.4))
    O = ornek or [('Yamac', 2600, 'Bulunan cüruf konisi'), ('Buyuk', 1500, 'Bulunamayan alçak koni'), ('Boz1', 2600, 'Koni olarak adlandırılan lav kubbesi'), (None, 12000, 'Kayıtta olmayan işaret')]
    for a, harf, (ad, h, bas) in zip(ax.ravel(), 'abcd', O):
        if ad: r = K1.loc[ad]; x, y = float(r.x), float(r.y)
        else: r = None; p = P[(abs(P.x - 590833) < 600) & (abs(P.y - 4277587) < 600)].iloc[0]; x, y = float(p.x), float(p.y)
        m = 15 if h <= 4000 else 30; harita(a, x - h, x + h, y - h, y + h, m, renkli=True, soluk=1.); a.set(xticks=[], yticks=[]); a.set_title(f'({harf}) {T(bas)}')
        d = np.hypot(P.x - x, P.y - y); i = d.idxmin() if d.min() < (700 if ad else 10) else None
        if r is not None: a.add_patch(Circle((x, y), r.cap / 2, fill=False, ec='white', lw=2.6, zorder=3)); a.add_patch(Circle((x, y), r.cap / 2, fill=False, ec=INK, lw=1.2, ls=(0, (3.5, 2.5)), zorder=5)); alt = T('Kayıt: {}, yükseklik {} m, taban çapı {} km').format(T('cüruf konisi' if r.tur == 'koni' else 'lav kubbesi'), f'{r.yuk:.0f}', tr(r.cap / 1000, 2))
        else: alt = T('Kayıtta yok; jeoloji haritasında Üst Kretase gabrosu')
        if i is not None: p = P.loc[i]; a.add_patch(Circle((p.x, p.y), p.cap / 2, fill=False, ec=INK, lw=1.3, zorder=4, path_effects=[pe.withStroke(linewidth=2.8, foreground='white')])); alt += T('\nModel: {}, {} puan').format(TUR[p.tur], tr(p.puan, 1) if p.puan % 1 else int(p.puan))
        else: alt += T('\nModel: işaret yok')
        a.text(.5, -.02, alt, transform=a.transAxes, ha='center', va='top', fontsize=7.6, linespacing=1.35); km = 1 if h <= 4000 else 5; olcek(a, x - h + .07 * 2 * h, y - h + .075 * 2 * h, km * 1000, f'{km} km')
        if harf == 'a': kuzey(a, x + .88 * h, y + .62 * h, .2 * h)
        print(' ', harf, ad, 'yarı genişlik', h, alt.replace('\n', ' | '))
    hh = [Line2D([], [], color=INK, lw=1.3), Line2D([], [], color=INK, lw=1.2, ls=(0, (3.5, 2.5)))]; f.legend(hh, [T('Modelin işareti (birleştirilmiş, verdiği çapla)'), T('Kayıttaki baca (ölçülen taban çapıyla)')], loc='lower center', ncol=2, columnspacing=2, bbox_to_anchor=(.5, .0))
    f.subplots_adjust(left=.01, right=.99, top=.965, bottom=.095, wspace=.03, hspace=.19); kaydet(f, 'sekil7_ornek_pencereler')


def s8():
    """Kapadokya'daki kaldera önerileri ve rastgele yerler: konum ve dört görünümün puanları."""
    q = pd.read_csv(S / 'opus_kimliksiz/kapadokya.csv'); on = pd.read_csv(S / 'kapadokya_oneriler.csv', encoding='utf-8-sig').set_index('oneri'); L = al(S / 'kimliksiz.json'); yad = {'M001': T('Sayısal aday 1'), 'M002': T('Sayısal aday 2'), 'Genç Acıgöl': 'Acıgöl'}
    hd = pd.read_csv(S / 'hakem_duzeltme/kapadokya_yer.csv').set_index('ad'); cizilen = set(hd.index[(hd.tur == 'rastgele') & (hd.oneri_gorunum > 0)]); assert len(hd) == 27 and len(cizilen) == 6   # sonradan (hakem_duzeltme.py): en yüksek puanlı çizimi bir öneriyle örtüşen rastgele yerler
    rs = pd.DataFrame([dict(ad=o['ad'], x=o['hx'], y=o['hy'], D=o['D']) for o in L if o['tur'] == 'rastgele']).drop_duplicates('ad'); assert len(rs) == 18 and len(q) == 108 and set(q[q.tur == 'öneri'].ad) == set(on.index)
    g = q.groupby(['tur', 'ad'], sort=False).puan.mean(); sira = g['öneri'].sort_values(ascending=False); H = 3.6; h = .5 * 7.2 * (B[3] - B[2]) / (B[1] - B[0]) / H; f = plt.figure(figsize=(7.2, H)); a = f.add_axes([.045, .95 - h, .5, h]); harita(a, *B, 100, abart=2.2)
    for r in rs.itertuples(): a.add_patch(Circle((r.x, r.y), r.D / 2, fill=False, ec=TURUNCU if r.ad in cizilen else '#6f6f6f', lw=1. if r.ad in cizilen else .7, ls=(0, (2.5, 2)), zorder=3))
    yer = {'Genç Acıgöl': (-6500, 3500, 'right'), 'Nevşehir–Acıgöl': (9000, 4500, 'left'), 'Derinkuyu': (11000, 11500, 'left'), 'Güzelyurt': (-6000, 2500, 'right'), 'Çiftlik': (4500, -8500, 'left'), 'M001': (-3600, 0, 'right'), 'Misli': (9000, -3000, 'left')}
    for i, ad in enumerate(sira.index, 1):
        r = on.loc[ad]; a.add_patch(Circle((r.x, r.y), r.D_km * 500, fill=False, ec=MAVI, lw=1.3, zorder=4, path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])); dx, dy, ha = yer.get(ad, (0, r.D_km * 500 + 2300, 'center'))
        a.text(r.x + dx, r.y + dy, str(i), ha=ha, va='center', fontsize=7.8, fontweight='semibold', color=INK, path_effects=HALE, zorder=6)
    derece(a, *B); olcek(a, B[0] + 6000, B[2] + 6000, 20000, '20 km'); kuzey(a, B[1] - 6000, B[3] - 19000, 9000); a.set_title('(a)', pad=3)
    a.legend([Line2D([], [], color=MAVI, lw=1.3), Line2D([], [], color='#6f6f6f', lw=.7, ls=(0, (2.5, 2))), Line2D([], [], color=TURUNCU, lw=1., ls=(0, (2.5, 2)))], [T('Öneri (alınan çapla)'), T('Rastgele yer'), T('Rastgele yer, penceresinde bir öneri çizilen')], loc='upper left', bbox_to_anchor=(-.01, -.115), ncol=1, fontsize=7, handletextpad=.5, labelspacing=.3)
    b = f.add_axes([.75, .95 - h, .222, h]); rm = g['rastgele']; rt = rm[~rm.index.isin(cizilen)]; rc = rm[rm.index.isin(cizilen)]; b.axvspan(rt.min(), rt.max(), color='#ececec', zorder=0); b.axvline(rt.median(), color='#9a9a9a', lw=.8, zorder=1); kay = (-.27, -.09, .09, .27)
    elmas = lambda x, y: b.scatter(x, y, s=17, marker='D', facecolors='white', edgecolors=INK, linewidths=.9, zorder=5)
    for i, ad in enumerate(sira.index):
        v = q[(q.ad == ad) & (q.tur == 'öneri')].sort_values(['puan', 'tanindi']).reset_index(drop=True); assert len(v) == 4; b.plot([v.puan.min(), v.puan.max()], [i, i], color='#b9c9dc', lw=1.2, zorder=2); t = v.tanindi.astype(bool).values; yy = i + np.array(kay)
        b.scatter(v.puan[~t], yy[~t], s=17, c=MAVI, edgecolors='white', linewidths=.5, zorder=3); b.scatter(v.puan[t], yy[t], s=15, facecolors='white', edgecolors=MAVI, linewidths=1.1, zorder=3); b.plot([sira[ad]] * 2, [i - .38, i + .38], color=INK, lw=1.5, zorder=4); elmas(hd.hedef_puan[ad], i)
    i = len(sira) + .35; j = i + 1.2; b.scatter(rt, [i - .16] * len(rt), s=15, c='#8a8a8a', edgecolors='white', linewidths=.4, zorder=3); b.scatter(rc, [j - .16] * len(rc), s=15, c=TURUNCU, edgecolors='white', linewidths=.4, zorder=3); elmas(hd.hedef_puan[rt.index], [i + .2] * len(rt)); elmas(hd.hedef_puan[rc.index], [j + .2] * len(rc))
    b.set_yticks(list(range(len(sira))) + [i, j]); b.set_yticklabels([f'{k}  {yad.get(ad, ad).replace('–', '-')}' for k, ad in enumerate(sira.index, 1)] + [T('Rastgele, öneri\nçizilmeyen ({} yer)').format(len(rt)), T('Rastgele, bir öneri\nçizilen ({} yer)').format(len(rc))], fontsize=7.5, color=INK); i = j
    b.set(xlim=(-4, 100), ylim=(i + .75, -.7), xlabel=T('Puan')); b.set_xticks([0, 25, 50, 75, 100]); b.set_title('(b)', pad=3, x=-.98); b.tick_params(axis='y', length=0)
    for s in ('top', 'right', 'left'): b.spines[s].set_visible(False)
    b.legend([Line2D([], [], marker='o', color='none', mfc=MAVI, mec='white', ms=5), Line2D([], [], marker='o', color='none', mfc='white', mec=MAVI, mew=1.1, ms=4.6), Line2D([], [], color=INK, lw=1.5), Line2D([], [], marker='D', color='none', mfc='white', mec=INK, mew=.9, ms=4.2), Line2D([], [], marker='o', color='none', mfc='#8a8a8a', mec='white', ms=5), Rectangle((0, 0), 1, 1, fc='#ececec', ec='none')],
             [T(v) for v in ('Görünüm, yer tanınmadı', 'Görünüm, yer tanındı', 'Dört görünümün ortalaması', 'Hedefle örtüşen yapının puanı (ortalama)', 'Rastgele yerin ortalaması', 'Öneri çizilmeyen rastgele yerlerin aralığı, ortancası')], loc='upper right', bbox_to_anchor=(1.03, -.15), ncol=2, columnspacing=1.2, fontsize=7, handletextpad=.5, labelspacing=.3)
    kaydet(f, 'sekil8_kapadokya_onerileri'); print('  rastgele ortalamalar', round(rm.min(), 1), round(rm.median(), 1), round(rm.max(), 1), '| öneri çizilmeyen', round(rt.min(), 1), round(rt.median(), 2), round(rt.max(), 1), '| çizilen', sorted(cizilen)); print('  sıra', {i: (ad, round(float(v), 1)) for i, (ad, v) in enumerate(sira.items(), 1)})


if __name__ == '__main__':
    F = dict(zip('12345678', (s1, s2, s3, s4, s5, s6, s7, s8)))
    for k in ([k for k in sys.argv[1:] if k != '--en'] or list(F)): F[k]()
