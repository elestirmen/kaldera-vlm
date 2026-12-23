"""Uslular ve ark. 2021 (JVGR 416, 107280; ön baskı CC BY 4.0, data/papers/Uslular0.pdf) Şekil 1B'den Kuvaterner bacalarının konumu.
Bacalar beyaz çerçeveli, eş yarıçaplı daireler; her biri çerçevesinin görünen yayından bulunur. Renk anahtarı Şekil 2'ninkidir (kırmızı koni, yeşil dom,
mavi maar, turuncu tüf halkası); Şekil 1'in lejantı renkleri kaydırmış: metin ve Tablo 1 Erciyes'te dom, Eğrikuyu'da koni çokluğu verir.
Çıktı sonuc/volkan_kayit.csv. Denetim: küme başına sayı (Tablo 1) ve şeklin gölgesinin GEM-15 ile kayması."""
import fitz, io, pandas as pd
from PIL import Image
from ortak import *
PX = 50000 / 739.75; X0, Y0 = 354, 925                    # 550000 D ve 4250000 K çizgileri (çerçevedeki siyah-beyaz geçişleri, piksel)
# Şekildeki 16 büyük volkan (turuncu üçgen), piksel; simge konumu yaklaşıktır, yapının tam merkezi olmayabilir
BUYUK = dict(Acıgöl=(1634.5, 685.5), Erdaş=(1682.8, 809), Hasandağ=(1122.2, 1361.5), Keçiboyduran=(1339.6, 1417.5), Keçikalesi=(1033.2, 1470), Çınarlı=(1656.8, 1231.5), Tepeköy=(1759.9, 1370.5), Melendiz=(1572.5, 1471),
             Karacadağ=(633.2, 1987.5), Erkilet=(2607.1, 209.5), Hamurcu=(2448.4, 335.5), Seksenveren=(2409.9, 469.5), Tekkedağ=(2366.8, 607), Erciyes=(2749.7, 671.5), Koçdağ=(2896, 739.5), Develi=(2870.2, 1151.5))
harita = lambda px, py: (550000 + (px + .5 - X0) * PX, 4250000 - (py + .5 - Y0) * PX)
RENK = dict(koni=(232, 97, 107), dom=(136, 200, 130), maar=(72, 123, 182), halka=(255, 127, 0))
KUME = dict(EVC=(2413, 289, 3158, 875), NAVC=(1422, 481, 1923, 770), DVC=(1303, 787, 1923, 1148), HKVC=(737, 1152, 1537, 1492), EMF=(737, 1520, 1517, 1960), KMF=(232, 2018, 584, 2301))
TABLO1 = dict(EVC=(40, 100, 1, 0), NAVC=(10, 24, 6, 2), DVC=(28, 30, 1, 0), HKVC=(33, 11, 1, 0), EMF=(110, 0, 8, 1), KMF=(17, 1, 4, 0))

def sekil(sayfa=64):
    p = fitz.open(V2.parent / 'data/papers/Uslular0.pdf'); return np.asarray(Image.open(io.BytesIO(p.extract_image(p[sayfa - 1].get_images(full=True)[0][0])['image'])).convert('RGB')).astype(int)

def daireler(a, R=9.3):
    h, w, _ = a.shape; sinif = np.full((h, w), -1); renkler = {}
    s = a.max(2) - a.min(2)
    for i, (k, c) in enumerate(RENK.items()):
        # küme kutusunun yarı saydam örtüsü renkleri açabildiği için uzaklık açıklıkla birlikte ölçülür
        t = np.min([np.abs(a - (np.array(c) * (1 - o) + 255 * o)).sum(2) for o in (0, .15, .3)], 0); sinif[(t < 45) & (s > 50)] = i
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False); dx, dy = np.cos(th), np.sin(th); parlak = a.min(2)
    aday = []; ic = cv2.blur((sinif >= 0).astype('float32'), (9, 9)); al_ = lambda M, x, y: M[np.clip(np.rint(y).astype(int), 0, h - 1), np.clip(np.rint(x).astype(int), 0, w - 1)]
    for y, x in np.argwhere(ic > .55):
        en = None
        for ox in (0, .5):
            for oy in (0, .5):
                X, Y = x + ox, y + oy; halka = np.max([al_(parlak, X + (R + d) * dx, Y + (R + d) * dy) for d in (-.4, .3)], 0); icr = al_(sinif, X + (R - 2.5) * dx, Y + (R - 2.5) * dy)
                icp = al_(parlak, X + (R - 2.5) * dx, Y + (R - 2.5) * dy); ok = (icr >= 0) & (halka - icp > 45)
                if en is None or ok.mean() > en[0]: en = (ok.mean(), X, Y, ok, icr)
        if en[0] >= .17: aday.append(en)
    aday.sort(key=lambda t: -t[0]); son = []; dolu = np.zeros((h, w), bool)
    for _, X, Y, ok, icr in aday:
        hx, hy = np.rint(X + R * dx).astype(int), np.rint(Y + R * dy).astype(int); yeni = ok & ~dolu[np.clip(hy, 0, h - 1), np.clip(hx, 0, w - 1)]
        k = np.bincount(icr[ok], minlength=4); ardisik = max(len(q) for q in ''.join('1' if v else '0' for v in np.r_[yeni, yeni]).split('0'))
        if yeni.mean() < .17 or ardisik < 9 or any(np.hypot(X - u[0], Y - u[1]) < 3.2 for u in son): continue
        son.append((X, Y, list(RENK)[k.argmax()], round(ok.mean(), 2))); [cv2.circle(q := dolu.astype('uint8'), (int(round(X)), int(round(Y))), int(round(R)), 1, 5)] and dolu.__ior__(q.astype(bool))
    return son

def kayma(a, duzelt=lambda X, Y: (X, Y)):
    """Şeklin gri gölgesi ile GEM-15'ten aynı ızgarada üretilen gölge arasındaki öteleme (m), 400 piksellik parçalarda."""
    z = np.load(VERI / 'kapadokya_40m.npy'); M = len(z); from kapadokya import B; cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2; out = []
    gri = a.mean(2).astype('float32')
    for px, py in [(x, y) for x in range(700, 2600, 260) for y in range(420, 1700, 260)]:
        q = 200; X, Y = duzelt(harita(np.arange(px - q, px + q), 0)[0], harita(0, np.arange(py - q, py + q))[1]); c, r = (X - cx) / 40 + M / 2 - .5, (cy - Y) / 40 + M / 2 - .5
        if c[0] < 0 or r[0] < 0 or c[-1] >= M or r[-1] >= M: continue
        C, R_ = np.meshgrid(c.astype('float32'), r.astype('float32')); d = cv2.remap(np.nan_to_num(z).astype('float32'), C, R_, cv2.INTER_LINEAR); gy, gx = np.gradient(cv2.GaussianBlur(d, (0, 0), 1), PX)
        g = (.7 + gx * .7 + gy * .7) / np.sqrt(1 + gx ** 2 + gy ** 2); g = (g - cv2.GaussianBlur(g, (0, 0), 15)).astype('float32'); s = gri[py - q:py + q, px - q:px + q]; s = np.clip(s - cv2.medianBlur(s.astype('uint8'), 31), -40, 40).astype('float32')
        win = cv2.createHanningWindow((2 * q, 2 * q), cv2.CV_32F); (ux, uy), e = cv2.phaseCorrelate(g, s, win); out.append((px, py, ux * PX, -uy * PX, e))
    return np.array(out)

if __name__ == '__main__':
    a = sekil(); L = [(x, y, t, y_) for x, y, t, y_ in daireler(a) if not (x < 1260 and y < 600) and not (x > 2235 and y > 1350)]
    k = kayma(a); i = k[:, 4] > .15; X, Y = harita(k[i, 0], k[i, 1]); u = lambda V, s: np.poly1d(np.polyfit(V, s, 1))
    fx, fy = u(X, k[i, 2]), u(Y, k[i, 3]); duzelt = lambda X, Y: (X - fx(X), Y - fy(Y)); k2 = kayma(a, duzelt); j = k2[:, 4] > .15
    print('kayma (m): parça', len(k), 'güvenli', i.sum(), 'önce', np.median(k[i, 2:4], 0).round(0), 'düzeltince', np.median(k2[j, 2:4], 0).round(0), 'kalan, ortanca ve %90', np.percentile(np.hypot(*k2[j, 2:4].T), [50, 90]).round(0))
    d = pd.DataFrame(L, columns=['px', 'py', 'tur', 'yay']); d['x'], d['y'] = duzelt(*harita(d.px, d.py)); d['kume'] = [next((k for k, (u, v, p, q) in KUME.items() if u - 12 < r.px < p + 12 and v - 12 < r.py < q + 12), '-') for r in d.itertuples()]
    t = d.pivot_table(index='kume', columns='tur', values='px', aggfunc='count', fill_value=0).reindex(columns=list(RENK), fill_value=0); t2 = pd.DataFrame(TABLO1, index=list(RENK)).T; print(t.join(t2, rsuffix='_tablo1').to_string()); d = d[(d.kume != '-') & ~((d.tur == 'halka') & [min(np.hypot(r.px - u, r.py - v) for u, v in BUYUK.values()) < 14 for r in d.itertuples()])]; print(len(d), t.sum().to_dict(), t2.sum().to_dict())
    d[['tur', 'kume', 'x', 'y', 'yay', 'px', 'py']].round(1).to_csv(SONUC / 'volkan_kayit.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame([(k, *np.round(duzelt(*harita(u - .5, v - .5)), 0)) for k, (u, v) in BUYUK.items()], columns=['ad', 'x', 'y']).to_csv(SONUC / 'volkan_buyuk.csv', index=False, encoding='utf-8-sig')
    im = Image.fromarray(a.astype('uint8')); from PIL import ImageDraw; g = ImageDraw.Draw(im)
    for r in d.itertuples(): g.ellipse([r.px - 2, r.py - 2, r.px + 2, r.py + 2], fill=dict(koni=(90, 0, 0), dom=(0, 70, 0), maar=(0, 0, 90), halka=(90, 40, 0))[r.tur])
    im.crop((2400, 280, 3170, 890)).resize((1540, 1220)).save(VERI / 'volkan_kayit_denetim.png'); im.crop((1300, 480, 1930, 1150)).resize((1260, 1340)).save(VERI / 'volkan_kayit_denetim2.png')
