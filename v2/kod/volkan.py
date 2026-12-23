"""Kapadokya volkan taraması: pencereler. `deneme`: tarama alanının dışındaki pencereler (boyut seçimi); `tarama`: bütün alan, iki geçiş.
Her pencere rastgele çeyrek dönüş ve aynalamayla verilir, gölgeleme sonradan hesaplanır; anahtar sonuc/volkan_pencere.json."""
import concurrent.futures as cf, sys
from PIL import Image
from ortak import *
from atlas_15m import oku15
from kapadokya import B
GOR = VERI / 'volkan'; TOHUM = 1998; N = 1512
def cevirme(z, op): z = np.rot90(z, op % 4); return (z[:, ::-1] if op >= 4 else z).copy()
def utm_(o, px, py):
    """Görüntü pikselinden UTM'ye; cevirme'nin tersi."""
    m = o['w'] / N; c, r = (N - 1 - px if o['op'] >= 4 else px), py
    for _ in range(o['op'] % 4): r, c = c, N - 1 - r                                # rot90'ın tersi
    return o['x'] + (c - (N - 1) / 2) * m, o['y'] - (r - (N - 1) / 2) * m
def izgara(w, adim, oynama, g):
    nx, ny = (int(np.ceil((b - a - w) / adim)) + 1 for a, b in ((B[0], B[1]), (B[2], B[3]))); X, Y = np.linspace(B[0] + w / 2, B[1] - w / 2, nx), np.linspace(B[2] + w / 2, B[3] - w / 2, ny)
    return [(float(x + g.uniform(-oynama, oynama)), float(y + g.uniform(-oynama, oynama))) for y in Y for x in X]
def yap(o):
    if not (GOR / f"{o['kod']}_local.jpg").exists():
        n = min(N, round(o['w'] / 15)); z = oku15(32636, o['x'], o['y'], o['w'], n); z = np.where(su(z), np.nan, z).astype('float32'); o['bos'] = round(float(np.isnan(z).mean()), 3)
        z = cv2.resize(z, (N, N), interpolation=cv2.INTER_CUBIC) if n < N else z; z = cevirme(z, o['op'])
        for v in ('height', 'local'): Image.fromarray(ciz(z, o['w'] / N, v)).save(GOR / f"{o['kod']}_{v}.jpg", quality=93, subsampling=0, optimize=True)
    return o
def uret(L, f, on):
    g = np.random.default_rng(TOHUM + 1); [L[i].update(kod=f'{on}{k + 1:03}') for k, i in enumerate(g.permutation(len(L)))]; GOR.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(8) as ex: L = sorted(ex.map(yap, L), key=lambda o: o['kod'])
    yaz(SONUC / f, L); print(f, len(L), 'boşluk en çok', max(o.get('bos', 0) for o in L))
if __name__ == '__main__':
    g = np.random.default_rng(TOHUM)
    if sys.argv[1] == 'deneme':
        D = [(14000, x, y) for x, y in ((555500, 4169500), (583500, 4186500), (595500, 4186000), (608500, 4187500), (726000, 4275500), (726500, 4262500), (640000, 4181000))] + [(24000, x, y) for x, y in ((556500, 4168000), (591000, 4183000), (730500, 4270000))]
        uret([dict(gecis=0, boy='kucuk', w=w, x=float(x), y=float(y), op=int(g.integers(8))) for w, x, y in D], 'volkan_deneme.json', 'W')
    else:
        w = float(sys.argv[2]) * 1000; adim = .75 * w; L = []
        for t in (1, 2): L += [dict(gecis=t, boy='kucuk', w=w, x=x, y=y) for x, y in izgara(w, adim, .1 * w, g)] + [dict(gecis=t, boy='buyuk', w=60000., x=x, y=y) for x, y in izgara(60000, 38000, 4000, g)]
        for o in L: o['op'] = int(g.integers(8))
        uret(L, 'volkan_pencere.json', 'V')
