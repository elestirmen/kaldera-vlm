"""Ortak yollar, GEM-15 uzaktan okuma ve gösterimler."""
import hashlib, json, math
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np, rasterio as rio, requests
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt

V2 = Path(__file__).resolve().parents[1]
VERI, SONUC = V2 / 'veri', V2 / 'sonuc'
KOK = 'https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/'
W, N = 60480, 1512          # pencere genişliği (m) ve piksel sayısı: 40 m/piksel
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',
           GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2')
cv2.setNumThreads(1)


@lru_cache(None)
def cevir(a, b): return Transformer.from_crs(a, b, always_xy=True)


def utm(lon, lat): return (32600 if lat > 0 else 32700) + math.floor((lon + 180) / 6) + 1


def karo_url(lat, lon):
    on = lambda n: ('p' if n // 10 * 10 >= 0 else 'm') + str(abs(n // 10 * 10))
    ad = lambda n: ('m' if n < 0 else '') + str(abs(n))
    return KOK + f'{on(lat)}_{on(lon)}/w{ad(lon)}s{ad(lat)}/dtm/zall/mosaic.tif'


@lru_cache(None)
def var(u):
    for _ in range(4):
        try:
            r = requests.head(u, timeout=30)
            if r.status_code in (200, 404): return r.status_code == 200
        except requests.RequestException: pass
    raise RuntimeError('erişilemedi ' + u)


def oku(epsg, x, y, w, n, ov):
    """Verilen UTM penceresini GEM-15'ten okur. ov: kaynak genel görünüm düzeyi (0 = 30 m, 3 = 240 m)."""
    t = from_origin(x - w / 2, y + w / 2, w / n, w / n)
    z = np.full((n, n), np.nan, 'float32')
    a, b, c, d = cevir(epsg, 4326).transform_bounds(x - w / 2, y - w / 2, x + w / 2, y + w / 2)
    for la in range(math.floor(b), math.ceil(d)):
        for lo in range(math.floor(a), math.ceil(c)):
            u = karo_url(la, (lo + 180) % 360 - 180)
            if not var(u): continue
            with rio.Env(**ENV), rio.open('/vsicurl/' + u, overview_level=ov) as ds:
                reproject(rio.band(ds, 1), z, dst_transform=t, dst_crs=f'EPSG:{epsg}', src_nodata=np.nan, dst_nodata=np.nan,
                          init_dest_nodata=False, resampling=Resampling.bilinear if ov else Resampling.average)
    return z


def su(z):
    """Su ya da veri boşluğu maskesi: NaN veya deniz düzeyinde dümdüz hücre."""
    a = np.nan_to_num(z, nan=0.)
    duz = cv2.blur(a * a, (5, 5)) - cv2.blur(a, (5, 5)) ** 2 < 1e-3
    return ~np.isfinite(z) | (duz & (np.abs(a) < 2))


# --- Gösterimler: ilk çalışmanın codebase/terrain.py çizimiyle aynı ---
def _yum(z, s):
    if s <= 3: return cv2.GaussianBlur(z, (0, 0), s)
    k = 2 * round(.96 * s) + 1
    for _ in range(3): z = cv2.blur(z, (k, k))
    return z


def _renk(a, c):
    lut = np.stack([np.interp(np.arange(256), np.linspace(0, 255, len(c)), k) for k in np.array(c).T], -1)
    return lut[np.clip(a * 255, 0, 255).astype(np.uint8)].astype('float32')


def ciz(z, m, gorunum):
    bos = ~np.isfinite(z); a = z.copy()
    if bos.any():
        i = distance_transform_edt(bos, return_distances=False, return_indices=True); a[bos] = z[tuple(i[:, bos])]
    gy, gx = np.gradient(_yum(a, .95), m); s = np.hypot(gx, gy)
    if gorunum == 'height':
        lo, hi = np.percentile(a, [.4, 99.6]); q = np.clip((a - lo) / max(hi - lo, 1.), 0, 1)
        isik = (.92 + 1.8 * (gx + gy) * .57) / np.sqrt(1 + 5 * s ** 2)
        im = _renk(q, [(38, 75, 100), (77, 129, 134), (139, 176, 141), (205, 205, 148), (213, 167, 106), (198, 131, 92),
                       (230, 200, 168), (250, 246, 237)]) * np.clip(.23 + .84 * isik, .34, 1.32)[:, :, None]
    else:
        p = a - _yum(a, len(a) / 24.); r = a - _yum(a, len(a) / 130.)
        d = .66 * np.tanh(p / max(5, p.std() * 1.45)) + .34 * np.tanh(r / max(3, r.std() * 1.9))
        im = _renk(.5 + .5 * d, [(24, 69, 113), (71, 143, 183), (229, 232, 222), (209, 142, 74), (139, 47, 32)]) \
            * (1 - .37 * np.tanh(4 * s))[:, :, None]
    im = np.clip(im, 0, 255).astype(np.uint8); im[bos] = 128
    return im


def ozet(b): return hashlib.sha256(b).hexdigest()
def yaz(f, v): f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(v, indent=1, ensure_ascii=False), encoding='utf8')
def al(f): return json.loads(f.read_text(encoding='utf8'))
