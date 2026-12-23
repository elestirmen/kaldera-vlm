"""Ek 4: kimliksiz pencereler. Arazi döndürülür, aynalanır, ölçeği değiştirilir; gölgeleme sonra hesaplanır. Anahtar sonuc/kimliksiz.json."""
import concurrent.futures, pandas as pd
from PIL import Image
from ortak import *
from kapadokya import B
GOR = VERI / 'kimliksiz'; TOHUM = 777
def plan():
    g = np.random.default_rng(TOHUM); L = al(SONUC / 'pencereler.json'); gen = {}; out = []
    def ekle(kod, epsg, x, y, D, w, **k):
        r, t = .18 * w * np.sqrt(g.random()), g.uniform(0, 2 * np.pi)
        out.append(dict(kod=kod, epsg=epsg, hx=x, hy=y, D=D, w=w, x=x + r * np.cos(t), y=y + r * np.sin(t), aci=float(g.uniform(0, 360)), ayna=bool(g.random() < .5), **k))
    for o in L: gen.setdefault(o['saha'], float(np.clip(3.2 * o['D'] * g.uniform(.8, 1.25), 24000, 100000)))
    for o in L: ekle(o['kod'], o['epsg'], o['x'] + (o['hx'] - N / 2) * 40, o['y'] - (o['hy'] - N / 2) * 40, o['D'], gen[o['saha']], saha=o['saha'], tur=o['tur'], grup=o['grup'], ma=o['ma'], ad=o['ad'])
    q = pd.read_csv(SONUC / 'kapadokya_oneriler.csv', encoding='utf-8-sig'); Y = [(r.oneri, r.x, r.y, r.D_km * 1000, 'öneri') for r in q.itertuples()]; R = []
    while len(R) < 18:
        x, y = g.uniform(B[0] + 12e3, B[1] - 12e3), g.uniform(B[2] + 12e3, B[3] - 12e3)
        if min(np.hypot(x - a[1], y - a[2]) for a in Y + R) > 12000: R.append((f'Rastgele {len(R) + 1}', x, y, float(g.choice([a[3] for a in Y])), 'rastgele'))
    for i, (ad, x, y, D, tur) in enumerate(Y + R):
        for v in range(4): ekle(f'Z{i * 4 + v + 1:03}', 32636, x, y, D, float(np.clip(3.2 * D * g.uniform(.8, 1.25), 24000, 100000)), saha=f'Z{i + 1}', tur=tur, grup='Z', ma=None, ad=ad)
    return out
def yap(o):
    if (GOR / f"{o['kod']}_local.jpg").exists(): return
    m = o['w'] / N; n = int(np.ceil(N * 1.45)); z = oku(o['epsg'], o['x'], o['y'], n * m, n, 0)
    z = np.where(su(z), np.nan, z).astype('float32'); A = cv2.getRotationMatrix2D((n / 2 - .5, n / 2 - .5), o['aci'], 1); A[:, 2] -= (n - N) / 2
    z = cv2.warpAffine(z, A, (N, N), flags=cv2.INTER_LINEAR, borderValue=float('nan')); z = z[:, ::-1].copy() if o['ayna'] else z
    dx, dy = (o['hx'] - o['x']) / m + n / 2 - .5, (o['y'] - o['hy']) / m + n / 2 - .5; px, py = A @ [dx, dy, 1]; o['px'], o['py'] = float(N - 1 - px if o['ayna'] else px), float(py)
    o['bos'] = round(float(np.isnan(z).mean()), 3); GOR.mkdir(parents=True, exist_ok=True)
    for v in ('height', 'local'): Image.fromarray(ciz(z, m, v)).save(GOR / f"{o['kod']}_{v}.jpg", quality=93, subsampling=0, optimize=True)
if __name__ == '__main__':
    L = plan()
    with concurrent.futures.ThreadPoolExecutor(8) as ex: list(ex.map(yap, L))
    yaz(SONUC / 'kimliksiz.json', L); print(len(L), 'boşluk en çok', sorted(((o['bos'], o['kod'], o['ad']) for o in L), reverse=True)[:6])
