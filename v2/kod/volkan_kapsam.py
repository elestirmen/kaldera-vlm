"""Sonradan yapılan, protokolde olmayan hesap: kayıt yalnız makalenin kesikli dikdörtgenlerinde var. Uyum bu alanlarda yeniden ölçülür; yazı altında
kaldığı için okunamamış simgeler (GIZLI, büyütülmüş şekilden elle) ve makalenin metninde geçen ama şekle çizilmeyen Cora Maarı eklenir.
Çıktı sonuc/opus_volkan/kapsam.csv."""
import numpy as np, pandas as pd
from analiz_volkan import V2, ESIK, B, olc
from volkan_kayit import KUME
C = V2 / 'sonuc/opus_volkan'; A = pd.read_csv(C / 'isaret.csv'); K = pd.read_csv(C / 'kayit.csv'); T = pd.read_csv(V2 / 'sonuc/volkan_kayit.csv'); bir = np.ones
M = np.linalg.lstsq(np.c_[T.x, T.y, bir(len(T))], T[['px', 'py']].values, rcond=None)[0]; G = np.linalg.lstsq(np.c_[T.px, T.py, bir(len(T))], T[['x', 'y']].values, rcond=None)[0]
GIZLI = [('maar', 1644.7, 720.4), ('koni', 1657.9, 710.6), ('koni', 1646.6, 706), ('koni', 1712.7, 834.5), ('dom', 1175.9, 1380.9), ('dom', 1184.6, 1384.7), ('dom', 1292.6, 1439.1)]; CORA = (700319., 4281429.)
def icte(xy): p = np.c_[xy, bir(len(xy))] @ M; return np.any([(p[:, 0] > u) & (p[:, 0] < s) & (p[:, 1] > v) & (p[:, 1] < t) for u, v, s, t in KUME.values()], 0)
g = np.c_[[(a, b) for _, a, b in GIZLI], bir(len(GIZLI))] @ G; k0 = K[['x', 'y']].values; k0 = k0[icte(k0)]; k1 = np.r_[k0, g, [CORA]]; R = []
def ekle(ad, s, k):
    r = olc(s, k); rg = np.random.default_rng(5); h = lambda q: (q[:, 0] // 10000 * 1000 + q[:, 1] // 10000).astype(int); hs, hk = h(s), h(k); u = np.unique(np.r_[hs, hk]); F = []
    from analiz_volkan import esle
    e = np.asarray(esle(s, k, 500)[0]).reshape(-1, 2).astype(int); ms, mk = np.isin(np.arange(len(s)), e[:, 0]), np.isin(np.arange(len(k)), e[:, 1]); say = np.array([[(hs == b).sum(), ms[hs == b].sum(), (hk == b).sum(), mk[hk == b].sum()] for b in u])
    for _ in range(2000): t = say[rg.integers(0, len(u), len(u))].sum(0); F.append((t[3] / max(t[2], 1), t[1] / max(t[0], 1), 2 * t[1] / max(t[0] + t[2], 1)))
    q = np.percentile(F, [2.5, 97.5], 0).round(3); R.append(dict(olcu=ad, **r, bulunan_ga=q[:, 0], kayitli_ga=q[:, 1], F1_ga=q[:, 2]))
for ad, e in (('puan ≥ 35', ESIK), ('puan ≥ 50', 50), ('puan ≥ 65', 65)):
    s = A[A.puan >= e]; q = s[['x', 'y']].values; i = icte(q); kucuk = ~s.tur.isin(['composite_volcano', 'caldera']).values
    ekle(f'{ad}, kapsanan alan', q[i], k0); ekle(f'{ad}, kapsanan alan, gizli simgeler ve Cora ekli', q[i], k1); ekle(f'{ad}, ayrıca yalnız koni/dom/maar işaretleri', q[i & kucuk], k1)
    print(ad, 'işaret', len(s), 'kapsam dışında', (~i).sum(), 'bunların küçük yapı olanı', (~i & kucuk).sum())
R = pd.DataFrame(R); print(R.round(3).to_string()); R.to_csv(C / 'kapsam.csv', index=False, encoding='utf-8-sig')
s = A[(A.puan >= ESIK)]; d = np.hypot(s.x.values[:, None] - k1[-8:, 0], s.y.values[:, None] - k1[-8:, 1]).min(0); print('gizli + Cora en yakın işaret m', d.round()); print('kapsam payı', round(np.mean(icte(np.stack(np.meshgrid(np.linspace(B[0], B[1], 300), np.linspace(B[2], B[3], 200)), -1).reshape(-1, 2))), 3))
