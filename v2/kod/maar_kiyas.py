"""Sonradan yapılan, protokolde olmayan denetim (23 Aralık 2026).
1) Uslular ve ark. (2026, Volcanica 9(2), 905-933) bölgede 18 Kuvaterner maarı veriyor; M1-M10 tarama alanında. Merkezler makalenin Şekil 3'ünden
   (M8 ve M10 Şekil 2'den) elle okundu, okuma hatası 0,1-0,3 km. Her maara en yakın maar türündeki işaret ile en yakın kubbe işareti yazılır.
2) Haritada yazı altında kalan yedi simge (volkan_kapsam.GIZLI) ile Cora, düzeltilmiş kayda eklenince uyumun değişip değişmediğine bakılır.
3) Kayıtsız işaretlerin küçük ölçekli derleme haritasındaki (Chorlton 2007; kayitsiz.csv, jeoloji_dunya) dökümü.
Çıktı sonuc/opus_volkan/maar_kiyas.csv ve kayitsiz_jeoloji.csv."""
import numpy as np, pandas as pd
from pyproj import Transformer
from scipy.spatial.distance import cdist
from analiz_volkan import V2, ESIK, esle
from volkan_kapsam import GIZLI, CORA, G
C = V2 / 'sonuc/opus_volkan'; ILERI = Transformer.from_crs(4326, 32636, always_xy=True); GERI = Transformer.from_crs(32636, 4326, always_xy=True); xy = lambda t: t[['x', 'y']].values.astype(float)
MAAR = {'M1 Cora': (35.3015, 38.6578), 'M2 İnallı': (34.5205, 38.5693), 'M3 Kalecitepe': (34.5300, 38.5590), 'M4 Acıgöl-N': (34.5470, 38.5430), 'M5 Korudağ': (34.5725, 38.5050),
        'M6 İcik': (34.6145, 38.5075), 'M7 Narlıgöl': (34.4555, 38.3400), 'M8 Yıpraktepe': (34.0926, 38.2336), 'M9 Obruk': (34.0190, 38.0020), 'M10 Leşkeri': (34.2305, 37.9674)}
A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); K = pd.read_csv(C / 'duzeltilmis_kayit.csv'); e, _ = esle(xy(P), xy(K)); assert len(e) == 208
P['eslesen_tur'] = ''; P.loc[e[:, 0], 'eslesen_tur'] = K.tur.values[e[:, 1]]; P['lon'], P['lat'] = GERI.transform(P.x.values, P.y.values)

R = []
for ad, (lo, la) in MAAR.items():
    p = np.array([ILERI.transform(lo, la)]); s = dict(maar=ad, boylam=lo, enlem=la)
    for tur in ('maar', 'lava_dome'):
        q = P[P.tur == tur]; d = cdist(p, xy(q))[0]; j = d.argmin(); s |= {f'{tur}_m': round(d[j]), f'{tur}_puan': q.puan.values[j]}
    km = K[K.tur == 'maar']; d = cdist(p, xy(km))[0]; s |= dict(kayitta=bool(d.min() <= 700), kayit_m=round(d.min())); R.append(s)
R = pd.DataFrame(R); print(R.to_string()); R.to_csv(C / 'maar_kiyas.csv', index=False, encoding='utf-8-sig')
m = P[P.tur == 'maar'].copy(); d = cdist(xy(m), np.c_[ILERI.transform(*np.array(list(MAAR.values())).T)]); m['maar'] = np.where(d.min(1) <= 950, np.array(list(MAAR))[d.argmin(1)], ''); m['uzak'] = d.min(1).round()
print(m[['lon', 'lat', 'cap', 'puan', 'eslesen_tur', 'maar', 'uzak']].round(4).to_string())

kay = np.r_[np.c_[K.x - K.x_ed50.astype(float), K.y - K.y_ed50.astype(float)]].mean(0); g = np.c_[[(a, b) for _, a, b in GIZLI], np.ones(len(GIZLI))] @ G + kay; ek = np.r_[g, [CORA]]
uz = cdist(ek, xy(K)).min(1); print('gizli + Cora: düzeltilmiş kayda en yakın baca (m)', uz.round()); yeni = ek[uz > 250]
for ad, k in (('düzeltilmiş kayıt', xy(K)), (f'{len(yeni)} eksik yapı ekli', np.r_[xy(K), yeni])):
    n = len(esle(xy(P), k)[0]); print(ad, 'kayıt', len(k), 'eşleşen', n, 'bulunan', round(n / len(k), 3), 'kayıtlı', round(n / len(P), 3), 'F1', round(2 * n / (len(P) + len(k)), 3))

y = P.drop(index=e[:, 0]).copy(); J = pd.read_csv(C / 'kayitsiz.csv'); d = cdist(xy(y), xy(J)); y['jeoloji'] = np.where(d.min(1) <= 1, J.jeoloji_dunya.values[d.argmin(1)], ''); y['kayit_m'] = cdist(xy(y), xy(K)).min(1).round()
b = pd.read_csv(V2 / 'sonuc/volkan_buyuk.csv'); buyuk = y.tur.isin(['composite_volcano', 'caldera']) & (cdist(xy(y), xy(b)).min(1) <= 5000); y['kalan'] = ~buyuk & (y.kayit_m > 1000)
print(len(y), 'kayıtsız;', int(y.kalan.sum()), 'kalan'); print(y[y.kalan].jeoloji.value_counts().to_string()); z = y[y.kalan & ~y.jeoloji.str.startswith('Cenozoic sedimentary')]
print(z[['lon', 'lat', 'tur', 'cap', 'puan1', 'puan2', 'puan', 'jeoloji']].round(3).to_string()); y.sort_values('puan', ascending=False).round(4).to_csv(C / 'kayitsiz_jeoloji.csv', index=False, encoding='utf-8-sig')
