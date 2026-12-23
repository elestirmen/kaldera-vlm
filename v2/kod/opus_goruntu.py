"""Opus kolları için eksik görüntüler: aynalanmış kıyas pencereleri ve Kapadokya ızgarası (15 pencere). Ağ kullanmaz."""
import random
from PIL import Image
from ortak import *
from kapadokya import B
GOR = VERI / 'goruntu'
def kaydet(a, f): Image.fromarray(a).save(f, quality=93, subsampling=0, optimize=True)
def pencere(z, kod):
    z = np.where(su(z), np.nan, z).astype('float32')
    for v in ('height', 'local'):
        if not (GOR / f'{kod}_{v}_ayna.jpg').exists():
            a = ciz(z, W / N, v); kaydet(a[:, ::-1].copy(), GOR / f'{kod}_{v}_ayna.jpg')
            if kod[0] == 'K': kaydet(a, GOR / f'{kod}_{v}.jpg')
if __name__ == '__main__':
    M = 4256; cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2; z = np.load(VERI / 'kapadokya_40m.npy')
    yer = [(i, j) for i in (710, 1372, 2033) for j in (0, 686, 1372, 2058, 2744)]; random.Random(99).shuffle(yer)
    K = [dict(kod=f'K{n + 1:02}', satir=i, sutun=j, x=cx + (j + N / 2 - M / 2) * 40, y=cy - (i + N / 2 - M / 2) * 40) for n, (i, j) in enumerate(yer)]
    yaz(SONUC / 'kapadokya_pencereler.json', K)
    for k in K: pencere(z[k['satir']:k['satir'] + N, k['sutun']:k['sutun'] + N], k['kod'])
    for o in al(SONUC / 'pencereler.json'): pencere(np.load(VERI / 'dem' / (o['kod'] + '.npy')), o['kod'])
    print('görüntü', len(list(GOR.glob('*.jpg'))))
