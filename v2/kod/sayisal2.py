"""S2: işaretten bağımsız dairesel örgütlenme. eta2 = yalnız yarıçapa bağlı ortalama profilin açıkladığı değişkenlik."""
import concurrent.futures
from ortak import *
from sayisal import ADIM, YARICAP, ACI

RR = np.linspace(.15, 1.5, 10)


def tara2(z):
    m = W / N; q = cv2.blur(np.nan_to_num(z), (5, 5)); g = cv2.blur(np.isfinite(z).astype('float32'), (5, 5))
    q = np.where(g > .6, q / np.maximum(g, .01), np.nan).astype('float32')
    c = np.arange(ADIM // 2, N, ADIM); Y, X = np.meshgrid(c, c, indexing='ij'); out = []
    for R in YARICAP:
        dx, dy = (RR[:, None] * np.sin(ACI)).ravel(), (RR[:, None] * np.cos(ACI)).ravel()
        j = np.round(X[..., None] + dx * R / m).astype(int); i = np.round(Y[..., None] - dy * R / m).astype(int)
        ic = (i >= 0) & (i < N) & (j >= 0) & (j < N)
        v = np.where(ic, q[np.clip(i, 0, N - 1), np.clip(j, 0, N - 1)], np.nan); ok = np.isfinite(v); w = ok.astype('float32')
        v0 = np.nan_to_num(v); n = np.maximum(w.sum(-1, keepdims=True), 1)
        # ağırlıklı düzlem çıkar
        A = np.stack([np.ones_like(dx), dx, dy], -1)                      # (k,3)
        AtA = np.einsum('...k,ka,kb->...ab', w, A, A) + np.eye(3) * 1e-3; Atb = np.einsum('...k,ka->...a', w * v0, A)
        b = np.linalg.solve(AtA, Atb[..., None])[..., 0]; e = (v0 - np.einsum('...a,ka->...k', b, A)) * w
        e = e.reshape(*e.shape[:2], len(RR), len(ACI)); ww = w.reshape(e.shape)
        nr = np.maximum(ww.sum(-1), 1); mu = e.sum(-1) / nr; top = (e ** 2).sum((-1, -2)); gm = (e.sum((-1, -2)) / n[..., 0])
        ara = (nr * (mu - gm[..., None]) ** 2).sum(-1); std = np.sqrt(top / n[..., 0])
        eta = ara / np.maximum(top - n[..., 0] * gm ** 2, 1e-6)
        out.append(np.where((ok.mean(-1) >= .7) & (std > max(15, .006 * R)), eta, np.nan))
    return np.array(out, 'float32'), c


def yap(o):
    z = np.load(VERI / 'dem' / (o['kod'] + '.npy')); z = np.where(su(z), np.nan, z).astype('float32')
    from sayisal import tara
    np.savez_compressed(VERI / 'puan' / (o['kod'] + '.npz'), S=tara(z)[0], S2=tara2(z)[0])
    return o['kod']


if __name__ == '__main__':
    (VERI / 'puan').mkdir(exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(3) as ex: print(len(list(ex.map(yap, al(SONUC / 'pencereler.json')))))
