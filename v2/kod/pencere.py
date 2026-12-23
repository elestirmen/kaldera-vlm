"""Kıyas pencerelerini 40 m/piksel üretir ve modele gidecek görüntüleri çizer."""
import concurrent.futures, random
from PIL import Image
from ortak import *

GOR = VERI / 'goruntu'


def isler():
    """Her pencereye sınıfı ele vermeyen rastgele bir kod verir; anahtar yalnız yerelde durur."""
    s = [q for q in al(SONUC / 'sahalar.json') if 'kontrol' in q]; out = []
    for q in s:
        for tur in ('P', 'C'):
            c = q if tur == 'P' else q['kontrol']
            out.append(dict(saha=q['id'], tur=tur, epsg=q['epsg'], x=c['x'], y=c['y'], D=q['D'] * 1000, grup=q['grup'], ma=q['ma'],
                            ad=q['ad'], hx=N / 2 + q['ox'] / (W / N), hy=N / 2 - q['oy'] / (W / N)))   # hedefin piksel yeri
    random.Random(4711).shuffle(out)
    for i, o in enumerate(out): o['kod'] = f'P{i + 1:03}'
    return out


def yap(o):
    f = VERI / 'dem' / (o['kod'] + '.npy')
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True); np.save(f, oku(o['epsg'], o['x'], o['y'], W, N, 0))
    GOR.mkdir(parents=True, exist_ok=True)
    if not (GOR / f"{o['kod']}_local.jpg").exists():
        z = np.load(f); m = su(z); z = np.where(m, np.nan, z).astype('float32')
        for v in ('height', 'local'):
            Image.fromarray(ciz(z, W / N, v)).save(GOR / f"{o['kod']}_{v}.jpg", quality=93, subsampling=0, optimize=True)
    return o['kod']


if __name__ == '__main__':
    L = isler(); yaz(SONUC / 'pencereler.json', L)
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for i, k in enumerate(ex.map(yap, L)):
            if i % 20 == 0: print(i, k, flush=True)
    print('pencere', len(L))
