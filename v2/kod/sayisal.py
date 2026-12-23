"""S kolu: 36 yönlü halka puanı (ilk protokolün tanımı), bütün merkez ve yarıçaplarda."""
import concurrent.futures
from ortak import *

ADIM = 14                                   # merkez ızgarası, piksel (560 m)
YARICAP = np.geomspace(2500, 22500, 14)     # m
ACI = np.radians(np.arange(0, 360, 10))


def tara(z):
    """Puan küpü (yarıçap, satır, sütun). NaN: 36 yönün %70'inden azı geçerli."""
    m = W / N; q = cv2.blur(np.nan_to_num(z), (5, 5)); g = cv2.blur(np.isfinite(z).astype('float32'), (5, 5))
    q = np.where(g > .6, q / np.maximum(g, .01), np.nan).astype('float32')
    c = np.arange(ADIM // 2, N, ADIM); Y, X = np.meshgrid(c, c, indexing='ij'); out = []
    for R in YARICAP:
        h = {}
        for k in (.6, .9, 1., 1.1, 1.4):
            j = np.round(X[..., None] + k * R / m * np.sin(ACI)).astype(int); i = np.round(Y[..., None] - k * R / m * np.cos(ACI)).astype(int)
            ic = (i >= 0) & (i < N) & (j >= 0) & (j < N)
            h[k] = np.where(ic, q[np.clip(i, 0, N - 1), np.clip(j, 0, N - 1)], np.nan)
        kenar = (h[.9] + h[1.] + h[1.1]) / 3; gec = np.isfinite(kenar + h[.6] + h[1.4])
        with np.errstate(invalid='ignore'):
            d = (kenar - h[.6] >= max(20, .012 * R)) & (kenar - (h[.6] + h[1.4]) / 2 >= max(10, .005 * R)) & gec
        p = .6 * d.mean(-1) + .4 * (d[..., :18] & d[..., 18:]).mean(-1)
        out.append(np.where(gec.mean(-1) >= .7, p, np.nan))
    return np.array(out, 'float32'), c


def hedefte(P, c, hx, hy, D):
    """Hedefe uyan (0,4 D; çap oranı 0,5-2) en yüksek puan ve bütün penceredeki en yüksek puan."""
    m = W / N; Y, X = np.meshgrid(c, c, indexing='ij'); yer = np.hypot(X - hx, Y - hy) * m <= .4 * D
    r = (2 * YARICAP / D >= .5) & (2 * YARICAP / D <= 2)
    return float(np.nanmax(np.where(yer[None] & r[:, None, None], P, -1))), float(np.nanmax(np.nan_to_num(P, nan=-1)))


def yap(o):
    z = np.load(VERI / 'dem' / (o['kod'] + '.npy')); P, c = tara(np.where(su(z), np.nan, z).astype('float32'))
    h, w = hedefte(P, c, o['hx'], o['hy'], o['D'])
    k, i, j = np.unravel_index(np.nanargmax(np.nan_to_num(P, nan=-1)), P.shape)
    # Sıra: hedefe uyan en iyi puan, pencerede üst üste binmeyen kaçıncı aday olurdu?
    return dict(kod=o['kod'], saha=o['saha'], tur=o['tur'], grup=o['grup'], ma=o['ma'], D=o['D'], ad=o['ad'], hedef=h, pencere=w,
                enx=float(c[j]), eny=float(c[i]), enR=float(YARICAP[k]))


if __name__ == '__main__':
    import pandas as pd
    L = al(SONUC / 'pencereler.json')
    with concurrent.futures.ProcessPoolExecutor(3) as ex: d = pd.DataFrame(ex.map(yap, L))
    d.to_csv(SONUC / 'sayisal.csv', index=False, encoding='utf-8-sig'); print(d.groupby(['grup', 'tur'])[['hedef', 'pencere']].median())
