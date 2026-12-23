"""Makalenin tabloları ve metinde geçen sayılar; yalnız kayıtlı sonuç dosyalarını okur, model çağrısı yapmaz.
Çıktı: cikti/ altında tablo3 ... tablo6 (CSV; ayırıcı ';', ondalık ',') ve makale_sayilari.json.
Tarama sayıları düzeltilmiş kayıtla (sonuc/opus_volkan/duzeltilmis_kayit.csv) ve kilitli kuralla (puan >= 35, 500 m, bire bir) hesaplanır.
Tablo 3'ün yalnız veritabanı kalderalarını alan satırları sonradan yapılmıştır: önce duyarlilik.py çalıştırılır (sonuc/duyarlilik/).
Tablo 4'ün kapsanan alandaki süzgeç satırları ile Tablo 6 sonradan yapılan hesaplara dayanır: önce hakem_duzeltme.py çalıştırılır (sonuc/hakem_duzeltme/).
python makale_tablo.py"""
import json, numpy as np, pandas as pd
from pathlib import Path
from pyproj import Transformer
from scipy.spatial.distance import cdist
from analiz_volkan import V2, ESIK, B, esle, olc
from volkan_kapsam import icte, M; from volkan_kayit import KUME

S = V2 / 'sonuc'; C = S / 'opus_volkan'; HD = S / 'hakem_duzeltme'; YAYIN = V2 / 'cikti'
xy = lambda t: t[['x', 'y']].values.astype(float); yuzde = lambda a, b: round(100 * a / b, 1); R = {}
ED = Transformer.from_crs(23036, 32636, always_xy=True)


def kappa(a, o):
    po = float((a == o).mean()); pe = sum(float((a == t).mean()) * float((o == t).mean()) for t in set(a) | set(o)); return po, (po - pe) / (1 - pe)


def tr(x, n=2): return f"{x:.{n}f}".replace('.', ',')
def ga(v, n=2, carp=1):
    a, b = (float(q) * carp for q in str(v).strip('[]').split()); return f"{tr(a, n)}–{tr(b, n)}"
def pdeg(p): return '< 0,001' if p < .001 else tr(p, 3)


def tarama():
    A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK].reset_index(drop=True); K = pd.read_csv(C / 'duzeltilmis_kayit.csv'); K1 = pd.read_csv(C / 's1_kayit.csv')
    e, u = esle(xy(P), xy(K)); assert len(P) == 337 and len(K) == 357 and len(e) == 208 == int(K.bulundu.sum()) and (K.isaret.values[e[:, 1]] == e[:, 0]).all()
    t = dict(isaret_hepsi=len(A), isaret=len(P), kayit=len(K), eslesen=len(e), bulunan=yuzde(len(e), len(K)), kayitli=yuzde(len(e), len(P)), F1=round(2 * len(e) / (len(P) + len(K)), 3), ortanca_uzaklik_m=round(float(np.median(u))),
             kayit_kaynak={k: [int(v.bulundu.sum()), len(v), yuzde(v.bulundu.sum(), len(v))] for k, v in K.groupby('kaynak')}, kayit_tur={k: [int(v.bulundu.sum()), len(v)] for k, v in K.groupby('tur')})
    # puan eşiğine göre (Şekil 6b)
    t['esik'] = {}
    for es in (20, 35, 50, 65, 80):
        q = olc(xy(A[A.puan >= es]), xy(K)); t['esik'][es] = dict(isaret=q['isaret'], eslesen=q['eslesen'], kayitli=round(100 * q['kayitli'], 1), bulunan=round(100 * q['bulunan'], 1), F1=round(q['F1'], 3))
    # kaydın kapsadığı alan (ön baskının haritasındaki dikdörtgenler; ED50)
    ip = icte(np.c_[ED.transform(P.x.values, P.y.values, direction='INVERSE')]); ik = icte(K[['x_ed50', 'y_ed50']].values.astype(float)); q = olc(xy(P)[ip], xy(K)[ik])
    g = np.stack(np.meshgrid(np.linspace(B[0], B[1], 600), np.linspace(B[2], B[3], 400)), -1).reshape(-1, 2)
    t['kapsam'] = dict(isaret=q['isaret'], kayit=q['kayit'], eslesen=q['eslesen'], kayitli=round(100 * q['kayitli'], 1), bulunan=round(100 * q['bulunan'], 1), F1=round(q['F1'], 3), disarida_isaret=int((~ip).sum()), alan_payi=round(100 * float(icte(np.c_[ED.transform(g[:, 0], g[:, 1], direction='INVERSE')]).mean()), 1))
    # tür: eşleşen kayıtlar; tüf halkası maar sayılır (istemdeki tanım)
    m = K[K.isaret >= 0]; kt = m.tur.replace('halka', 'maar').map(dict(koni='scoria_cone', dom='lava_dome', maar='maar')).values; ot = P.tur.values[m.isaret.values]; po, ka = kappa(kt, ot)
    tab = pd.crosstab(pd.Series(m.tur.replace('halka', 'maar').values, name='kayit'), pd.Series(ot, name='model')); t['tur'] = dict(uyum=round(100 * po, 1), kappa=round(ka, 3), capraz={k: {c: int(v) for c, v in r.items()} for k, r in tab.iterrows()})
    # yükseklik ve çap: yalnız ek tablodaki 193 baca (eşleştirme yalnız bu listeyle, s1_kayit.csv)
    assert len(K1) == 193 and int(K1.bulundu.sum()) == 147; say = lambda g: {str(k): [int(v.bulundu.sum()), len(v), yuzde(v.bulundu.sum(), len(v))] for k, v in g}
    t['yukseklik'] = say(K1.groupby(pd.cut(K1.yuk, [0, 40, 80, 1000]), observed=True)); t['cap'] = say(K1.groupby(pd.cut(K1.cap, [0, 450, 700, 1000, 5000]), observed=True)); t['s1_tur'] = say(K1.groupby('tur'))
    for tur, ad in (('koni', 'koni'), ('dom', 'kubbe')): t[f'yukseklik_{ad}'] = say(K1[K1.tur == tur].groupby(pd.cut(K1[K1.tur == tur].yuk, [0, 40, 80, 1000]), observed=True))
    y = K1[(K1.yuk > 80) & ~K1.bulundu]; t['yuksek_kacan'] = dict(n=len(y), tur=y.tur.value_counts().to_dict()); t['s1_ortanca'] = dict(yuk=round(float(K1.yuk.median())), cap=round(float(K1.cap.median())), yuk_bulunan=round(float(K1.yuk[K1.bulundu].median())), yuk_kacan=round(float(K1.yuk[~K1.bulundu].median())))
    t['s1_duzeltilmis_eslesme'] = [int(K[K.kaynak == 'S1'].bulundu.sum()), int((K.kaynak == 'S1').sum())]
    # volkanik alan: bacanın konumuna en yakın dikdörtgen (ön baskının haritası, ED50). Ek tablodaki etiket kullanılmaz: 193 bacanın 27'sinde konumla tutmuyor (Erciyes çevresindeki üç koni HKVC, Hasandağ'ın kuzeyindeki üç koni KMF etiketli)
    p = np.c_[K[['x_ed50', 'y_ed50']].values.astype(float), np.ones(len(K))] @ M; uz = np.array([np.hypot(np.clip(np.maximum(u - p[:, 0], p[:, 0] - s), 0, None), np.clip(np.maximum(v - p[:, 1], p[:, 1] - w), 0, None)) for u, v, s, w in KUME.values()])
    K['bolge'] = np.array(list(KUME))[uz.argmin(0)]; t['alan'] = say(K.groupby('bolge')); s1k = K[K.kaynak == 'S1']; ay = s1k.alan == s1k.bolge; assert (K.kume.isna() | (K.kume == K.bolge)).all()
    t['alan_etiket'] = dict(n=len(s1k), ayni=int(ay.sum()), farkli=int((~ay).sum()), koni=[int(ay[s1k.tur == 'koni'].sum()), int((s1k.tur == 'koni').sum())], kubbe=[int(ay[s1k.tur == 'dom'].sum()), int((s1k.tur == 'dom').sum())], dikdortgen_disi=int((uz.min(0) > 0).sum()))
    # kayıtsız işaretler
    y = P.drop(index=e[:, 0]).copy(); y['en_yakin_m'] = cdist(xy(y), xy(K)).min(1); Bv = pd.read_csv(S / 'volkan_buyuk.csv'); y['buyuk_km'] = cdist(xy(y), xy(Bv)).min(1) / 1000; y['icte'] = ip[y.index]
    buyuk = y.tur.isin(['composite_volcano', 'caldera']) & (y.buyuk_km <= 5); yakin = ~buyuk & (y.en_yakin_m <= 1000); kal = ~buyuk & ~yakin
    t['kayitsiz'] = dict(n=len(y), buyuk_volkan=int(buyuk.sum()), baca_1km=int(yakin.sum()), kalan=int(kal.sum()), kalan_kapsam_ici=int((kal & y.icte).sum()), kalan_kapsam_disi=int((kal & ~y.icte).sum()), kapsam_disi_hepsi=int((~y.icte).sum()),
                         iki_geciste=int(((y.puan1 >= ESIK) & (y.puan2 >= ESIK)).sum()), tur=y.tur.value_counts().to_dict(), puan65=int((y.puan >= 65).sum()), puan80=int((y.puan >= 80).sum()))
    oz = pd.read_csv(C / 'ozet.csv'); s1 = pd.read_csv(C / 's1_ozet.csv'); al = lambda d, **k: d[np.logical_and.reduce([d[a] == v for a, v in k.items()])].iloc[0]
    t['aralik'] = {a: al(s1, liste='düzeltilmiş liste', olcu='Opus, puan ≥ 35, 500 m')[a] for a in ('bulunan_ga', 'kayitli_ga', 'F1_ga', 'fark_F1_ga')}
    sz = al(s1, liste='düzeltilmiş liste', olcu='koni süzgeci'); t['suzgec'] = dict(eslesen=int(sz.eslesen), F1=round(float(sz.F1), 3), F1_ga=sz.F1_ga, bulunan_ga=sz.bulunan_ga); t['rastlanti_F1'] = round(float(al(s1, liste='düzeltilmiş liste', olcu='rastlantı: 2-4 km kaydırma').F1), 3)
    t['kapsam_ga'] = {a: al(s1, liste='düzeltilmiş liste', olcu='yalnız kaydın kapsadığı alan')[a] for a in ('bulunan_ga', 'kayitli_ga', 'F1_ga')}
    d = al(s1, liste='Data-S1', olcu='Opus, puan ≥ 35, 500 m'); t['s1'] = dict(eslesen=int(d.eslesen), bulunan=round(100 * d.bulunan, 1), bulunan_ga=d.bulunan_ga, suzgec=int(al(s1, liste='Data-S1', olcu='koni süzgeci').eslesen))
    k = al(oz, olcu='ANA: iki geçiş, puan ≥ 35, 500 m'); t['kilitli'] = dict(eslesen=int(k.eslesen), kayit=int(k.kayit), F1=float(k.F1), F1_ga=k.F1_ga, suzgec_F1=float(al(oz, olcu='koni süzgeci, aynı sayıda işaret').F1), rastlanti_F1=float(al(oz, olcu='rastlantı: işaretler 2-4 km kaydırılınca').F1))
    k = al(oz, olcu='tekrar: 2. geçiş, 1. geçişe karşı'); t['tekrar'] = dict(F1=float(k.F1), eslesen=int(k.eslesen), gecis1=int(k.kayit), gecis2=int(k.isaret))
    b = pd.read_csv(C / 'buyuk_kayit.csv'); t['buyuk'] = dict(n=len(b), bulunan=int(b.bulundu.sum()), kacan=b.ad[~b.bulundu].tolist()); yer = pd.read_csv(C / 'yer.csv'); t['yer'] = dict(n=len(yer), taninan=int((yer.hata_km <= 150).sum()), emin=int(((yer.hata_km <= 150) & (yer.guven >= 50)).sum()))
    L = json.loads((S / 'volkan_pencere.json').read_text('utf8')); t['pencere'] = {f"{b}_{g}": sum(1 for o in L if o['boy'] == b and o['gecis'] == g) for b in ('kucuk', 'buyuk') for g in (1, 2)}
    R['tarama'] = t
    # Tablo 4
    oran = lambda v, g=None: tr(v, 1) + (f" ({ga(g, 0, 100)})" if g is not None else ''); f1 = lambda v, g=None: tr(v) + (f" ({ga(g)})" if g is not None else ''); sz1 = al(s1, liste='Data-S1', olcu='koni süzgeci'); kz = al(oz, olcu='koni süzgeci, aynı sayıda işaret')
    k = al(oz, olcu='ANA: iki geçiş, puan ≥ 35, 500 m'); d = al(s1, liste='Data-S1', olcu='Opus, puan ≥ 35, 500 m'); t['kilitli'].update(bulunan_ga=k.bulunan_ga, kayitli_ga=k.kayitli_ga, rastlanti_ga=al(oz, olcu='rastlantı: işaretler 2-4 km kaydırılınca').F1_ga, suzgec_eslesen=int(kz.eslesen), suzgec_F1_ga=kz.F1_ga, fark_F1=float(al(oz, olcu='fark: Opus eksi süzgeç').F1), fark_F1_ga=al(oz, olcu='fark: Opus eksi süzgeç').F1_ga)
    t['fark_F1'] = round(t['F1'] - t['suzgec']['F1'], 3); t['s1']['datumsuz_uzaklik_m'] = round(float(al(s1, liste='Data-S1, datum düzeltilmeden', olcu='Opus, puan ≥ 35, 500 m').sapma_m)); t['s1']['uzaklik_m'] = round(float(d.sapma_m))
    hd = json.loads((HD / 'ozet.json').read_text('utf8'))['kapsanan_alan']; ks = hd['suzgec']; assert (hd['model']['isaret'], hd['model']['eslesen'], ks['isaret']) == (t['kapsam']['isaret'], t['kapsam']['eslesen'], t['kapsam']['isaret']); t['kapsam_suzgec'] = hd   # sonradan: kaydın kapsadığı alanda aynı sayıda tepe
    T4 = [('Düzeltilmiş kayıt, bütün alan', 'Model', len(P), len(K), len(e), oran(t['bulunan'], t['aralik']['bulunan_ga']), oran(t['kayitli'], t['aralik']['kayitli_ga']), f1(t['F1'], t['aralik']['F1_ga'])),
          ('Düzeltilmiş kayıt, bütün alan', 'Koni süzgeci', len(P), len(K), t['suzgec']['eslesen'], oran(yuzde(t['suzgec']['eslesen'], len(K)), t['suzgec']['bulunan_ga']), oran(yuzde(t['suzgec']['eslesen'], len(P))), f1(t['suzgec']['F1'], t['suzgec']['F1_ga'])),
          ('Düzeltilmiş kayıt, bütün alan', 'Kaydırılmış işaretler', len(P), len(K), '', '', '', f1(t['rastlanti_F1'])),
          ('Düzeltilmiş kayıt, kaydın kapsadığı alan', 'Model', t['kapsam']['isaret'], t['kapsam']['kayit'], t['kapsam']['eslesen'], oran(t['kapsam']['bulunan'], t['kapsam_ga']['bulunan_ga']), oran(t['kapsam']['kayitli'], t['kapsam_ga']['kayitli_ga']), f1(t['kapsam']['F1'], t['kapsam_ga']['F1_ga'])),
          ('Düzeltilmiş kayıt, kaydın kapsadığı alan', 'Koni süzgeci', ks['isaret'], t['kapsam']['kayit'], ks['eslesen'], oran(ks['bulunan'], ks['bulunan_ga']), oran(ks['kayitli'], ks['kayitli_ga']), f1(ks['F1'], ks['F1_ga'])),
          ('Düzeltilmiş kayıt, kaydın kapsadığı alan', 'Kaydırılmış işaretler', ks['isaret'], t['kapsam']['kayit'], '', '', '', f1(hd['kaydirma_F1'])),
          ('Yalnız ölçülmüş bacalar (ek tablo)', 'Model', len(P), 193, t['s1']['eslesen'], oran(t['s1']['bulunan'], t['s1']['bulunan_ga']), '', ''),
          ('Yalnız ölçülmüş bacalar (ek tablo)', 'Koni süzgeci', len(P), 193, int(sz1.eslesen), oran(100 * float(sz1.bulunan), sz1.bulunan_ga), '', ''),
          ('Haritadan okunan kayıt (önceden belirlenen çözümleme)', 'Model', len(P), t['kilitli']['kayit'], t['kilitli']['eslesen'], oran(100 * float(k.bulunan), k.bulunan_ga), oran(100 * float(k.kayitli), k.kayitli_ga), f1(float(k.F1), k.F1_ga)),
          ('Haritadan okunan kayıt (önceden belirlenen çözümleme)', 'Koni süzgeci', len(P), t['kilitli']['kayit'], int(kz.eslesen), oran(100 * float(kz.bulunan), kz.bulunan_ga), oran(100 * float(kz.kayitli)), f1(float(kz.F1), kz.F1_ga)),
          ('Haritadan okunan kayıt (önceden belirlenen çözümleme)', 'Kaydırılmış işaretler', len(P), t['kilitli']['kayit'], '', '', '', f1(t['kilitli']['rastlanti_F1'], t['kilitli']['rastlanti_ga']))]
    yaz('tablo4_tarama_uyumu', pd.DataFrame(T4, columns=['Kayıt ve alan', 'Yöntem', 'İşaret', 'Kayıt', 'Eşleşen', 'Bulunma oranı, % (%95 aralığı)', 'Kayıtlı işaret oranı, % (%95 aralığı)', 'F1 (%95 aralığı)']))
    # Tablo 5
    ad = {'koni': 'Cüruf konisi', 'dom': 'Lav kubbesi', 'maar': 'Maar', 'halka': 'Tüf halkası', 'S1': 'Ölçülmüş (ek tablo)', 'sekil': 'Ölçülmemiş (harita)', 'EVC': 'Erciyes', 'DVC': 'Derinkuyu', 'EMF': 'Eğrikuyu', 'NAVC': 'Nevşehir–Acıgöl', 'HKVC': 'Hasandağ–Keçiboyduran', 'KMF': 'Karapınar',
          '(0, 40]': '40 m ve altı', '(40, 80]': '40–80 m', '(80, 1000]': '80 m üstü', '(0, 450]': '450 m ve altı', '(450, 700]': '450–700 m', '(700, 1000]': '700–1000 m', '(1000, 5000]': '1000 m üstü'}
    T5 = [(g, ad.get(k, k), v[1], v[0], tr(v[2], 1)) for g, d in (('Tür', {k: v + [yuzde(*v)] for k, v in t['kayit_tur'].items()}), ('Kaynak', t['kayit_kaynak']), ('Volkanik alan', t['alan']), ('Tür (ölçülmüş bacalar)', t['s1_tur']), ('Yükseklik, cüruf konisi', t['yukseklik_koni']), ('Yükseklik, lav kubbesi', t['yukseklik_kubbe']), ('Yükseklik (ölçülmüş bacalar)', t['yukseklik']), ('Taban çapı (ölçülmüş bacalar)', t['cap'])) for k, v in d.items()]
    yaz('tablo5_bulunma_orani', pd.DataFrame(T5, columns=['Ölçüt', 'Sınıf', 'Kayıt', 'Bulunan', 'Oran (%)']))


def kaldera():
    y = pd.read_csv(S / 'opus_yineleme/ozet.csv'); k = pd.read_csv(S / 'opus_kimliksiz/ozet.csv'); e = pd.read_csv(S / 'opus_eski/ozet.csv'); f = lambda r: f"{tr(r.auc)} ({tr(r.auc_alt)}–{tr(r.auc_ust)})"; c = lambda r: f"{round(r.cift * r.n * 2) / 2:g} / {int(r.n)}".replace('.', ',')   # eşit puanlı çift yarım sayılır
    T3 = [('İlk tur, özgün pencereler', 'Kaldera – arazi', g, int(r.n), f(r), c(r), r.p) for g, r in ((g, k[(k.kume == 'bütün çiftler') & (k.grup == g) & (k.kol == 'ozgun')].iloc[0]) for g in ('Kuvaterner', 'Kuvaterner öncesi'))]
    T3 += [('İlk tur, dönüştürülmüş pencereler', 'Kaldera – arazi', g, int(r.n), f(r), c(r), r.p) for g, r in ((g, k[(k.kume == 'bütün çiftler') & (k.grup == g) & (k.kol == 'kimliksiz')].iloc[0]) for g in ('Kuvaterner', 'Kuvaterner öncesi'))]
    ad = dict(genc='Kuvaterner', yasli='Kuvaterner öncesi'); T3 += [('Yineleme', 'Kaldera – arazi' if r.kiyas == 'C' else 'Kaldera – yanardağ', ad[r.grup], int(r.n), f(r), c(r), r.p) for r in y[y.kume == 'yeni'].sort_values(['kiyas', 'grup']).itertuples()]
    T3 += [('İki tur birlikte', 'Kaldera – arazi', ad[r.grup], int(r.n), f(r), c(r), r.p) for r in y[y.kume == 'ilk + yeni'].itertuples()] + [('İki tur, iki üyesi de tanınmayan', 'Kaldera – arazi', ad[r.grup], int(r.n), f(r), c(r), r.p) for r in y[y.kume == 'ilk + yeni, ikisi de tanınmayan'].itertuples()]
    T3 += [('Yaşlı kaldera – yaşlı yanardağ: ' + r.kume.replace('ANA: ', ''), 'Kaldera – yanardağ' if r.kiyas == 'kaldera–yanardağ' else r.kiyas, 'Kuvaterner öncesi', int(r.n), f(r), c(r), r.p) for r in e.itertuples()]
    dy = pd.read_csv(S / 'duyarlilik/ozet.csv'); T3 += [('Sonradan (duyarlilik.py): ' + r.kume, r.kiyas, 'Kuvaterner öncesi', int(r.n), f(r), c(r), r.p) for r in dy[dy.kume != 'bütün'].itertuples()]          # veritabanı dışından eklenen altı kaldera çıkınca
    yaz('tablo3_kaldera_kiyasi', pd.DataFrame([r[:6] + (pdeg(r[6]),) for r in T3], columns=['Deney', 'Kıyas', 'Yaş grubu', 'Çift', 'AUC (%95 aralığı)', 'Doğru çift', 'p']))
    R['kaldera'] = [dict(zip(('deney', 'kiyas', 'grup', 'cift', 'auc', 'dogru', 'p'), r)) for r in T3]
    p = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); R['kaldera_puan_sutun'] = p.columns.tolist()
    q = pd.read_csv(S / 'opus_kimliksiz/kapadokya.csv'); g = q.groupby(['tur', 'ad'], sort=False).agg(puan=('puan', 'mean'), en_dusuk=('puan', 'min'), en_yuksek=('puan', 'max'), isabet=('isabet', 'sum'), tanindi=('tanindi', 'sum'), n=('puan', 'size')).reset_index()
    o = g[g.tur == 'öneri'].sort_values('puan', ascending=False); r = g[g.tur == 'rastgele']; R['kapadokya'] = dict(oneri={a.ad: [round(a.puan, 1), int(a.en_dusuk), int(a.en_yuksek), int(a.isabet), int(a.tanindi)] for a in o.itertuples()}, rastgele=dict(n=len(r), en_dusuk=round(float(r.puan.min()), 1), en_yuksek=round(float(r.puan.max()), 1), ortanca=round(float(r.puan.median()), 1), her_gorunumde_isaretlenen=int((r.isabet == r.n).sum()), oneri_her_gorunumde=int((o.isabet == o.n).sum())))
    dy = {'Genç Acıgöl': 'Druitt ve ark. 1995; Sunyé-Puchol ve ark. 2026', 'Nevşehir–Acıgöl': 'Froger ve ark. 1998', 'Derinkuyu': 'Froger ve ark. 1998', 'Güzelyurt': 'Atıcı ve ark. 2024', 'Çiftlik': 'Pasquarè ve ark. 1988; Hacıoğlu ve ark. 2023', 'Misli': 'Schumacher ve Mues-Schumacher 1996', 'Keçikalesi': 'Aydar ve Gourgaud 1998', 'M001': 'Ön aşamadaki sayısal tarama', 'M002': 'Ön aşamadaki sayısal tarama'}
    yad = {'M001': 'Sayısal aday 1', 'M002': 'Sayısal aday 2'}; on = pd.read_csv(S / 'kapadokya_oneriler.csv', encoding='utf-8-sig').set_index('oneri'); lo, la = Transformer.from_crs(32636, 4326, always_xy=True).transform(on.x.values, on.y.values); on['lon'], on['lat'] = lo, la
    R['kapadokya']['konum'] = {k: [round(float(v.lon), 3), round(float(v.lat), 3), float(v.D_km)] for k, v in on.iterrows()}
    # sonradan (hakem_duzeltme.py): hedefle örtüşen yapının puanı; rastgele yerler, en yüksek puanlı çizimi bir öneriyle örtüşenler ve örtüşmeyenler olarak ayrılır
    h = pd.read_csv(HD / 'kapadokya_yer.csv').set_index('ad'); assert len(h) == 27 and all(abs(h.puan[a.ad] - a.puan) < 1e-9 and h.ortusme[a.ad] == a.isabet and h.tanindi[a.ad] == a.tanindi for a in g.itertuples()); hr = h[h.tur == 'rastgele']; oa = lambda v: f"{tr(v.median(), 1)} ({tr(v.min(), 1)}–{tr(v.max(), 1)})"
    T6 = [(yad.get(a.ad, a.ad), dy[a.ad], f"{tr(on.lon[a.ad])}; {tr(on.lat[a.ad])}", tr(on.D_km[a.ad], 1), tr(a.puan, 1), tr(h.hedef_puan[a.ad], 1), f"{int(a.isabet)} / 4", f"{int(a.tanindi)} / 4") for a in o.itertuples()]
    T6 += [(f'Rastgele yerler, {ad} ({len(v)} yer)', '', '', '', oa(v.puan), oa(v.hedef_puan), f"{int(v.ortusme.sum())} / {4 * len(v)}", f"{int(v.tanindi.sum())} / {4 * len(v)}") for ad, v in (('penceresinde öneri çizilmeyen', hr[hr.oneri_gorunum == 0]), ('penceresinde bir öneri çizilen', hr[hr.oneri_gorunum > 0]))]
    yaz('tablo6_kapadokya_onerileri', pd.DataFrame(T6, columns=['Yer', 'Dayanak', 'Merkez (°D; °K)', 'Alınan çap (km)', 'Ortalama pencere puanı', 'Örtüşen yapının puanı', 'Örtüşen yapı çizilen görünüm', 'Yerin tanındığı görünüm']))
    R['kapadokya']['sonradan'] = json.loads((HD / 'ozet.json').read_text('utf8'))['kapadokya']


def cagri():
    import collections
    R['cagri'] = {d: dict(collections.Counter(f.name.split('-')[0] for f in (S / d / 'yanit').glob('*.json'))) for d in ('opus', 'opus_kimliksiz', 'opus_yineleme', 'opus_eski', 'opus_volkan', 'opus_volkan_deneme')}; R['cagri']['toplam'] = sum(sum(v.values()) for v in R['cagri'].values())
    R['cagri']['tarih'] = sorted({p['zaman'][:10] for d in ('opus', 'opus_kimliksiz', 'opus_yineleme', 'opus_eski', 'opus_volkan', 'opus_volkan_deneme') for p in json.loads((S / d / 'defter.json').read_text('utf8'))['partiler']})
    k = json.loads((S / 'karo_siniri/ozet.json').read_text('utf8')); R['karo_anahtar'] = list(k.keys())


def ek():
    """Metinde geçen, tabloya girmeyen sayılar."""
    T = Transformer.from_crs(32636, 4326, always_xy=True); k = np.array([T.transform(x, y) for x in (B[0], B[1]) for y in (B[2], B[3])])
    R['alan'] = dict(dogu_bati_km=(B[1] - B[0]) / 1000, kuzey_guney_km=(B[3] - B[2]) / 1000, km2=round((B[1] - B[0]) * (B[3] - B[2]) / 1e6), lon=[round(float(k[:, 0].min()), 2), round(float(k[:, 0].max()), 2)], lat=[round(float(k[:, 1].min()), 2), round(float(k[:, 1].max()), 2)])
    A = pd.read_csv(C / 'isaret.csv'); P = A[A.puan >= ESIK]; R['isaret'] = dict(tur=P.tur.value_counts().to_dict(), cap_ortanca_m=round(float(P.cap.median())), hepsi_tur=A.tur.value_counts().to_dict())
    on = pd.read_csv(S / 'kapadokya_oneriler.csv', encoding='utf-8-sig'); b = pd.read_csv(C / 'buyuk_isaret.csv'); kb = b[(b.tur == 'caldera') & (b.puan >= ESIK)]; D = cdist(xy(kb), xy(on)); R['buyuk_kaldera'] = [dict(puan=float(r.puan), cap_km=round(r.cap / 1000, 1), en_yakin_oneri=on.oneri[int(D[i].argmin())], uzaklik_km=round(float(D[i].min()) / 1000, 1)) for i, r in enumerate(kb.itertuples())]; R['buyuk_isaret'] = dict(n=int((b.puan >= ESIK).sum()), tur=b[b.puan >= ESIK].tur.value_counts().to_dict())
    c = pd.read_csv(S / 'opus_eski/cift.csv'); R['eski'] = dict(cift=len(c), oyuk=int(c.oyuk.sum()), puan_E_oyuk=round(float(c.puan_E[c.oyuk].mean()), 1), puan_E_diger=round(float(c.puan_E[~c.oyuk].mean()), 1), puan_P_ort=round(float(c.puan_P.mean()), 1), puan_E_ort=round(float(c.puan_E.mean()), 1), ilk8_oyuk=int(c.nlargest(8, 'puan_E').oyuk.sum()),
                     kaldera_ma_ortanca=round(float(c.kaldera_ma.median()), 1), yanardag_ma_ortanca=round(float(c.yanardag_ma.median()), 1), taninan_P=int(c.tan_P.sum()), taninan_E=int(c.tan_E.sum()), ikisi_de_taninmayan=int((~c.tan_P.astype(bool) & ~c.tan_E.astype(bool)).sum()), en_yuksek_E=c.nlargest(4, 'puan_E')[['yanardag', 'puan_E', 'oyuk']].round(1).values.tolist())
    p = pd.read_csv(S / 'opus_kimliksiz/puan.csv'); R['tanima_ilk'] = {t: dict(n=int((p.tur == t).sum()), ozgun=int((p.ozgun_hata_km[p.tur == t] <= 150).sum()), ozgun_ortanca_km=round(float(p.ozgun_hata_km[p.tur == t].median()), 1), kimliksiz=int((p.kimliksiz_hata_km[p.tur == t] <= 150).sum())) for t in ('P', 'C')}; R['tanima_ilk']['grup'] = p[p.tur == 'P'].grup.value_counts().to_dict(); R['tanima_ilk']['genislik_km'] = [float(p.genislik_km.min()), float(p.genislik_km.median()), float(p.genislik_km.max())]
    y = pd.read_csv(S / 'opus_yineleme/puan.csv'); R['tanima_yineleme'] = {f'{t}_{g}': [int((q.hata_km <= 150).sum()), len(q)] for (t, g), q in y.groupby(['tur', 'grup'])}; R['yineleme_kaynak'] = {f'{g}_{k}': int(v) for (g, k), v in y[y.tur == 'P'].groupby(['grup', 'kaynak']).size().items()}
    e = pd.read_csv(S / 'opus_eski/puan.csv'); e1 = e[e.hata_km.notna()]; R['tanima_eski'] = {t: [int((q.hata_km <= 150).sum()), len(q)] for t, q in e1.groupby('tur')}; R['eski_gorunum'] = dict(satir=len(e), yer=int(e.groupby(['saha', 'tur']).ngroups), puansiz=int(e.puan.isna().sum()))
    o = pd.read_csv(S / 'opus/ozet.csv'); R['ilk_tur_isabet'] = {f'{r.kol}_{r.tol}_{r.grup}': dict(n=int(r.n), isabet=float(r.isabet), sans=float(r.sans), fark=float(r.fark), alt=float(r.alt), ust=float(r.ust), auc=float(r.pencere_auc)) for r in o.itertuples() if r.grup in ('Kuvaterner', 'Kuvaterner öncesi')}
    kr = json.loads((S / 'karo_siniri/ozet.json').read_text('utf8')); R['karo'] = dict(ortusme_km2=kr['ortusme']['km2'], ortusme_en_buyuk_m=kr['ortusme']['en_buyuk_m'], glo30_gecis_m=kr['glo30']['gecis'], glo30_bos=kr['glo30']['glo30_bos_oran'], basamak=kr['cizgi_boyunca_basamak']['y']['uc_parcada_suren'], parca_km=kr['cizgi_boyunca_basamak']['y']['parca_km'], okuma_izi=kr['okuma_izi'], kabartma=kr['isaret']['kabartma'], gecis_1km=[c for c in kr['isaret']['cizgi'] if c['cizgi'] == 'karo gecisi' and c['uzaklik_m'] == 1000][0])


def yaz(ad, t): YAYIN.mkdir(parents=True, exist_ok=True); t.to_csv(YAYIN / f'{ad}.csv', index=False, sep=';', decimal=',', encoding='utf-8-sig'); print('\n' + ad); print(t.to_string(index=False))


if __name__ == '__main__':
    pd.set_option('display.width', 250); tarama(); kaldera(); cagri(); ek(); R['sonradan'] = {k: v for k, v in json.loads((HD / 'ozet.json').read_text('utf8')).items() if k != 'kapadokya'}
    (YAYIN / 'makale_sayilari.json').write_text(json.dumps(R, indent=1, ensure_ascii=False, default=str), encoding='utf8'); print(json.dumps(R, indent=1, ensure_ascii=False, default=str))
