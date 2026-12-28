"""Makalenin ek tabloları (S1: yinelemenin 18 yaşlı kalderası; S2: 48 yaşlı kaldera–yaşlı yanardağ çifti), kaynakları ve puanlarıyla;
S3: taramada kullanılan baca kaydı, S4: tür çizelgesi, S5: sonradan yapılan ek çözümlemeler (hakem2.py, hakem_duzeltme.py, duyarlilik.py ve
karo_siniri.py çıktılarından). S3'te ölçülü bacaların koordinat ve ölçüleri verilmez (kaynağın ek tablosu yeniden dağıtılmaz).
Yalnız kayıtlı dosyaları okur, model çağrısı yapmaz. Notlar İngilizceye burada çevrilir; kilitli listeler (yineleme_yasli.csv,
eski_yanardag.csv) değiştirilmez. Üç yanardağın kaynağı 23 Aralık 2026'da yeniden arandı ve burada tamamlandı (DUZELT).
Çıktı: cikti/ek_tablo_S1 ... S5.csv ve cikti/Supplementary_Tables_S1_S5.xlsx. python ek_tablo.py"""
import json, numpy as np, pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

S = Path(__file__).resolve().parents[1] / 'sonuc'; YAYIN = Path(__file__).resolve().parents[1] / 'cikti'; oku = lambda f: pd.read_csv(S / f, encoding='utf-8-sig'); al = lambda f: json.loads((S / f).read_text('utf8'))
WP = 'https://en.wikipedia.org/wiki/'
N1 = {'La Pacana': 'Centre from an encyclopaedia entry (5 km from the database position); diameter from a gravity study', 'Vilama': 'Centre and dimensions printed in the abstract of a research paper', 'Negra Muerta': 'Database coordinate coarse; centre from an encyclopaedia entry',
      'Aguas Calientes': 'Two sources give the same centre; dimensions from a 2010 paper', 'Monroe Peak': 'Centre agrees with the database position within 2 km', 'Bursum': 'Database position 15 km to the west and coarse; centre from the table of an encyclopaedia entry (0.1°)',
      'Mount Withington': 'Sources place it in the northern half of the San Mateo Mountains (0.1°); diameter from the database', 'Socorro': 'Database position 9 km to the east and coarse; centre from the table of an encyclopaedia entry (0.1°)',
      'Emory': 'Consistent with Emory Pass, after which it is named; database position 23 km to the east and coarse', 'San Juan': 'Detailed database coordinate; within 8 km of the table of an encyclopaedia entry', 'Uwaigusa': 'Detailed database coordinate; a gravity study places it northwest of Numazawa',
      'Wheelwright': 'Centre agrees with the database position within 6 km', 'Coranzuli': 'Centre printed in the abstract of a research paper', 'Little Walker': 'Centre consistent with the location described by the U.S. Geological Survey', 'Los Colorados': 'Age and diameter from a conference abstract',
      'Carrizalillo': 'Diameter from a 2025 study; deeply eroded', 'Crooked River': 'Centre (0.1°) consistent with the described margin (Smith Rock to Prineville)', 'Bennett Lake': 'Centre consistent with the location described in Geological Survey of Canada Bulletin 227'}
YOK = 'No caldera mentioned in the sources consulted'
N2 = {'Tatajachura': 'Crater open to the west; no caldera mentioned', 'Doña Inés': YOK, 'Volcán de la Peña': 'Sector collapses only; no caldera mentioned', 'Chaco': 'Sector-collapse amphitheatres, which the source separates from collapse calderas', 'Cerros Bravos-Barros Negros': 'Possible partial collapse to the northeast and an early ignimbrite; no caldera reported',
      'Chivinar': 'Source states that there is no evidence of caldera formation', 'Tebenquicho': YOK, 'Chimpa': 'Source reports no indication of a caldera; a collapse scarp cuts the edifice', 'Cerro Chela': YOK, 'Miño': YOK, 'Cerro Ratones': 'No caldera of its own; the Galán caldera is 70 km to the south', 'Chullkani': YOK, 'Anallajsi': YOK,
      'Cerro Márquez-Margarita': 'Eroded shield group whose central depressions have been misinterpreted as caldera collapse', 'Mamuta': 'Erosional depression about 6 km wide; central depressions of this shield group have been misinterpreted as caldera collapse',
      'Summer Coon volcano': 'No caldera mentioned; central intrusion exposed by erosion', 'Rainbow Range': YOK, 'Level Mountain': YOK, 'Maitland Volcano': YOK, 'Coquihalla Mountain': YOK, 'Skedaddle Mountain / Hot Springs Peak': YOK, 'Roop Mountain': YOK, 'Yamsay Mountain': YOK, 'Gearhart Mountain': YOK, 'Mount Baldy': YOK,
      'Luera Peak': 'Source names the centres with calderas separately; this one is not among them', 'Pelona Mountain': 'Source describes a summit crater, not a caldera', 'Mohon Mountains / Mohon Peak': 'No caldera proposed; the breached vent area is regarded as an erosional remnant', 'Hackberry Mountain': 'No caldera in the abstract of the thesis; full text not read', 'Bill Williams Mountain': YOK,
      'Drake Peak': 'Ring intrusion 3 km in diameter and doming, not collapse', 'Batamote Mountains': 'Amphitheatre attributed to collapse of the central part during extension and normal faulting, followed by erosion', 'Guffey volcanic center': YOK, 'Tweed / Mount Warning': 'Only an erosion caldera (about 30 km) reported', 'Nandewar': YOK, 'Canobolas': YOK, 'Comboyne': YOK,
      'Choke': 'No caldera mentioned; age source read in part', 'Guna': 'No caldera mentioned; age source read in part', 'Simien': 'No caldera mentioned; age source read in part', 'Napak': YOK, 'Moroto': YOK, 'Siroua / Sirwa': YOK, 'Mont Bangou': YOK, 'Kaiserstuhl': 'Gravitational failure of the central edifice; no collapse caldera',
      'Mount Kenya': 'Debris avalanches from repeated edifice collapse; no caldera mentioned', 'Mosonik': 'Source states that there is no summit crater or caldera', 'Tchabal Nganha': 'No caldera mentioned; petrological papers not read in full'}
TUR = {'bazaltik andezit merkezi (Bearwallow tipi)': 'basaltic andesite centre', 'bazaltik andezit volkanı, kraterinde latit domu': 'basaltic andesite volcano with latite dome', 'bileşik volkan': 'composite volcano', 'büyük dasit volkanı': 'dacite volcano', 'büyük kalkan': 'shield volcano', 'dom kompleksi (andezit-dasit)': 'dome complex',
       'kalkan': 'shield volcano', 'kalkan (aşınmış)': 'eroded shield volcano', 'kalkan (aşınmış, volkan boyunları kalmış)': 'eroded shield volcano with volcanic necks', 'kalkan + üstte stratovolkan ve domlar': 'shield volcano with stratovolcano and domes', 'kalkan / stratovolkan': 'shield volcano / stratovolcano',
       'kalkan / stratovolkan (aşınmış)': 'eroded shield volcano / stratovolcano', 'peralkalen kalkan': 'peralkaline shield volcano', 'riyolit merkezi (dom, derin aşınmış)': 'deeply eroded rhyolite centre', 'stratovolkan': 'stratovolcano', 'stratovolkan (aşınmış; merkezde dom ve tıkaçlar)': 'eroded stratovolcano with dome and plugs',
       'stratovolkan (aşınmış; merkezi stoklar ve ışınsal dayklar)': 'eroded stratovolcano with radial dykes', 'volkan (merkezi baca)': 'central-vent volcano'}
DUZELT = {'Mount Baldy': dict(yas_kaynak='https://pubs.usgs.gov/publication/pp1890N/full'), 'Batamote Mountains': dict(not_kaynak='https://doi.org/10.2181/036.045.0101'), 'Mount Kenya': dict(not_kaynak='https://ui.adsabs.harvard.edu/abs/2014GPC...123...44S')}


def kaynak_turu(u): return 'encyclopaedia entry' if 'wikipedia.org' in u else 'gazetteer' if any(k in u for k in ('geonames.org', 'topoquest.com', 'peakvisor.com')) else 'publication or survey'


def s1():
    y = oku('yineleme_yasli.csv').set_index('ad'); p = oku('opus_yineleme/puan.csv'); p = p[p.grup == 'yasli'].pivot(index='saha', columns='tur', values='puan'); r = []
    for o in al('yineleme_saha.json'):
        if o['grup'] != 'yasli': continue
        a = y.loc[o['ad']]; q = p.loc[o['id']]
        r.append({'ID': o['id'], 'Caldera': o['ad'], 'In collapse caldera database': 'yes' if o['kaynak'] == 'CCDB' else 'no', 'Latitude (°)': o['lat'], 'Longitude (°)': o['lon'], 'Longest diameter (km)': a.Dmax, 'Shortest diameter (km)': a.Dmin, 'Equivalent diameter (km)': round(o['D'], 1), 'Age (Ma)': o['ma'],
                  'Basis of centre and diameter': N1[o['ad']], 'Sources': a.kaynak, 'Score, caldera window': q.P, 'Score, terrain control': q.C, 'Volcano without caldera': o['V']['ad'], 'Score, volcano window': q.V})
    t = pd.DataFrame(r); assert len(t) == 18 and (t['In collapse caldera database'] == 'no').sum() == 6; return t


def s2():
    e = oku('eski_yanardag.csv').set_index('ad'); c = oku('opus_eski/cift.csv').set_index('saha'); ek = {o['id'] for o in al('yineleme_saha.json') if o['kaynak'] == 'ek'}; r = []
    for o in al('eski_saha.json'):
        v, a, q = o['E'], e.loc[o['E']['ad']], c.loc[o['id']]; ad, yer = v['ad'].rstrip(')').rsplit(' (', 1); D = DUZELT.get(ad, {}); ks, ys = a.koordinat_kaynak, D.get('yas_kaynak', a.yas_kaynak); assert ys.startswith('http') and q.yanardag == v['ad']
        r.append({'ID': o['id'], 'Caldera': o['P']['ad'].strip(), 'Caldera in database': 'no' if o['id'] in ek else 'yes', 'Caldera age (Ma)': round(o['P']['ma'], 6), 'Mean score, caldera': round(q.puan_P, 1), 'Volcano': ad, 'Location': yer.replace('ABD', 'USA').replace('Kanada', 'Canada'), 'Latitude (°)': a.lat, 'Longitude (°)': a.lon,
                  'Minimum age (Ma)': a.ma_min, 'Maximum age (Ma)': a.ma_max, 'Volcano type': TUR.get(a.tur, a.tur), 'Erosional or collapse depression reported': 'yes' if v['oyuk'] else 'no', 'Note on calderas and depressions': N2[ad], 'Diameter measured from terrain (km)': round(v['cap'] / 1000, 1), 'Ruggedness difference': round(v['fark'], 2),
                  'Mean score, volcano': round(q.puan_E, 1), 'Type of centre source': kaynak_turu(ks), 'Centre source': ks, 'Type of age source': kaynak_turu(ys), 'Age source': ys, 'Additional source': D.get('not_kaynak', '')})
    t = pd.DataFrame(r); assert len(t) == 48 and set(N2) == set(t.Volcano) and (t['Erosional or collapse depression reported'] == 'yes').sum() == 12 and (t['Caldera in database'] == 'no').sum() == 6; return t


def s3():
    t = oku('hakem2/kayit.csv'); assert len(t) == 357 and (t['Source'] == 'map').sum() == 164 and t.loc[t['Source'] != 'map', ['Longitude (° E)', 'Latitude (° N)']].isna().all().all(); return t.rename(columns={'Type in the record': 'Type in the inventory', 'Found': 'Detected', 'Distance to matched mark (m)': 'Distance to matched prediction (m)', 'Score of the matched mark': 'Score of the matched prediction'})          # dergi metnindeki terimler


def s4(): t = oku('hakem2/tur.csv'); assert t['total'].tolist() == [178, 167, 10, 2, 129]; return t.rename(columns={'Type in the record': 'Type in the inventory', 'not found': 'not detected'}).replace({'marks matching no record': 'unmatched predictions'})


def s5():
    """Ek çözümlemeler tek uzun çizelgede; sayılar sonuç dosyalarından okunur, elle yazılmaz."""
    R, H, K = al('hakem2/ozet.json'), al('hakem_duzeltme/ozet.json'), al('karo_siniri/ozet.json'); D = oku('duyarlilik/ozet.csv'); T = oku('hakem2/tablo3.csv'); Z = oku('opus_volkan/s1_ozet.csv'); r = []
    ek = lambda bolum, cozum, kume, n, sonuc, nt='': r.append({'Part': bolum, 'Analysis': cozum, 'Subset or setting': kume, 'n': n, 'Result': sonuc, 'Note': nt}); ar = lambda v, k=2: f'{v[0]:.{k}f}–{v[1]:.{k}f}'; oran = lambda v: f'{v[0]} of {v[1]}'
    k, a = R['kayit'], 'Vent inventory'; m = k['kalan_m']; h = k['harita_tur']
    ek(a, 'Symbols read from the map of the preprint', 'whole map', k['harita_simge'], f"{h['koni']} scoria cones, {h['dom']} lava domes, {h['maar']} maars, {h['halka']} tuff rings")
    ek(a, 'Counts given by the source', 'lava domes', '', f"table {k['kaynak_tablo1']['dom']}; text {k['kaynak_metni']['dom']}", 'Uslular et al. (2021), preprint'); ek(a, 'Counts given by the source', 'scoria cones', '', f"table {k['kaynak_tablo1']['koni']}; text {k['kaynak_metni']['koni']}")
    ek(a, 'Vents common to the supplementary table and the map', 'matched one-to-one within 500 m', k['ortak'], f"same type in both lists: {k['tur_ayni_yuzde']}%", f"of {k['ek_tablo']} vents in the table")
    ek(a, 'Residual offset after fitting (m)', 'common vents', k['ortak'], f"median {m['ortak_ortanca']}; 90th percentile {m['ortak_yuzde90']}"); ek(a, 'Residual offset after fitting (m)', 'vents used for the fit (closer than 250 m before fitting)', k['oturtmada_kullanilan'], f"median {m['oturtmaya_katilan_ortanca']}; 90th percentile {m['oturtmaya_katilan_yuzde90']}")
    ek(a, 'Residual offset after fitting (m)', 'vents left out of the fit, tenfold cross-validation', k['oturtmada_kullanilan'], f"median {m['disarida_birakilan_ortanca']}; 90th percentile {m['disarida_birakilan_yuzde90']}")
    ek(a, 'Table vents without a map symbol within 500 m', 'whole table; survey area', '', f"{k['karsiliksiz_ek_tablo']}; {k['karsiliksiz_alanda']}"); ek(a, 'Possible duplicates', 'unmatched map symbol of the same type within 1 km', len(k['olasi_cift_sayim']), '; '.join(f"{o['ad']} {o['uzak_m']} m" for o in k['olasi_cift_sayim']), 'flagged in Table S3')
    d0, d1 = Z[Z.liste == 'Data-S1, datum düzeltilmeden'].iloc[0], Z[(Z.liste == 'Data-S1') & Z.olcu.str.startswith('Opus')].iloc[0]; ek(a, 'Datum of the supplementary table', 'coordinates taken as WGS84; as ED50', 193, f"vents detected {d0.eslesen:.0f}; {d1.eslesen:.0f}. Median distance to matched prediction {d0.sapma_m:.0f} m; {d1.sapma_m:.0f} m")
    t, a = R['tarama'], 'Regional survey'
    for u in ('300', '500', '750'): ek(a, 'Matching distance', f'{u} m', t['uzaklik'][u]['eslesen'], f"F1 {t['uzaklik'][u]['F1']:.2f}; detection rate {t['uzaklik'][u]['bulunan']}%; match rate {t['uzaklik'][u]['kayitli']}%; cone filter F1 {H['uzaklik'][u]['suzgec']:.2f}", 'n: matched predictions')
    y = t['isaret_yaricapi']; ek(a, 'Matching distance', f"radius of each prediction (median {y['ortanca_yaricap_m']} m)", y['eslesen'], f"F1 {y['F1']:.2f}; detection rate {y['bulunan']}%; match rate {y['kayitli']}%"); y = t['yalniz_hedef_turler']
    ek(a, 'Predictions of the three inventory types only', f"{y['isaret']} predictions (scoria cone, lava dome, maar)", y['eslesen'], f"F1 {y['F1']:.2f}; detection rate {y['bulunan']}%; match rate {y['kayitli']}%"); ek(a, 'Ambiguity of the matching', 'inventoried vents with more than one prediction within 500 m; predictions with more than one inventoried vent', '', f"{t['cok_komsu']['kayit']} of 357; {t['cok_komsu']['isaret']} of 337")
    ek(a, 'Location and type both correct', 'all inventoried vents', t['tur_dogru'], f"{t['tur_dogru_kayit_yuzde']}% of the inventory; {t['tur_dogru_bulunan_yuzde']}% of the detected vents; F1 {t['F1_tur_ile']:.2f}", f"matching restricted to predictions of the same type: {t['tur_kisitli_esleme']['eslesen']} matched, F1 {t['tur_kisitli_esleme']['F1']:.2f}")
    for tr, ad in (('koni', 'scoria cones'), ('dom', 'lava domes'), ('maar', 'maars'), ('halka', 'tuff rings')): y = t['tur_ve_konum'][tr]; ek(a, 'Location and type both correct', ad, y['kayit'], f"detected {y['bulunan']}; detected and classified with the inventory type {y['tur_dogru']}", 'tuff rings count as correct when classified as maar' if tr == 'halka' else '')
    ka = t['kapsanan_alan']; sat = lambda o: f"{o['isaret']} predictions; {o['eslesen']} matched; detection rate {o['bulunan']}%; match rate {o['kayitli']}%; F1 {o['F1']:.2f}"
    for ad, o in (('model', ka['model']), ('cone filter, the 337 most prominent peaks of the survey area cropped to the mapped fields', ka['suzgec_kirpilmis']), ('cone filter, as many peaks reselected within the mapped fields as the model has predictions', ka['suzgec_yeniden_secilmis']), ('model, predictions of the three inventory types only', ka['model_yalniz_hedef_turler']), ('cone filter, the same number of peaks', ka['suzgec_ayni_sayida'])): ek(a, 'Mapped volcanic fields', ad, ka['kayit'], sat(o), 'n: inventoried vents')
    y = t['iki_koordinat']; ek(a, 'Measured vents that also have a map symbol', 'position of the table; position read from the map', y['ortak_baca'], f"detected {y['ek_tablo_yeriyle_bulunan']}; {y['harita_yeriyle_bulunan']}", f"median distance between the two positions {y['iki_yer_arasi_ortanca_m']} m"); ek(a, 'Vents read from the map only', 'no measurements', y['haritadan_eklenen']['kayit'], f"detected {y['haritadan_eklenen']['bulunan']}")
    for ad, o in R['kubbe'].items():
        if ad.startswith(('kesin', 'soru')): ek(a, 'Lava domes by type label in the supplementary table', 'Lava Dome' if ad.startswith('kesin') else 'Lava Dome?', o['kayit'], f"detected {o['bulunan']}; classified as lava dome {o['kubbe_denen']}; classified as scoria cone {o['koni_denen']}", f"median height {o['ortanca_yukseklik_m']:.0f} m; median basal diameter {o['ortanca_cap_m']:.0f} m")
    for ad, o in R['kubbe']['koniler'].items(): ek(a, 'Scoria cones by type label in the supplementary table', ad, o['kayit'], f"detected {o['bulunan']}; classified as scoria cone {o['koni_denen']}")
    y = R['kubbe']['bulunan_kubbelerin_bicimi']
    for ad, o in (('classified as lava dome', y['kubbe_denen']), ('classified as scoria cone', y['koni_denen'])): ek(a, 'Measured lava domes detected, by the type the model assigned', ad, o['n'], f"median height {o['yukseklik_m']:.0f} m; median basal diameter {o['cap_m']:.0f} m; median height/diameter {o['yukseklik_bolu_cap']:.2f}", f"Mann–Whitney p: height {y['p_yukseklik']:.2f}; diameter {y['p_cap']:.3f}; ratio {y['p_oran']:.3f}" if ad.endswith('dome') else '')
    g = R['regresyon']; ek(a, 'Logistic regression of detection on log height, log diameter and type', 'odds ratio per doubling of height', g['n'], f"{g['odds_yukseklik_iki_kat']:.2f} (95% CI {ar(g['wald'])}; {ar(g['blok'])} with {g['blok_sayisi']} resampled 10 km blocks)", f"p: height {g['p']['yuk']:.3f}; diameter {g['p']['cap']:.2f}; dome {g['p']['kubbe']:.3f}")
    ek(a, 'Logistic regression of detection on log height, log diameter and type', 'odds ratio, lava dome against scoria cone', g['n'], f"{g['odds_kubbe']:.2f} (95% CI {ar(g['odds_kubbe_wald'])})", f"interaction of height and type: p = {g['p_etkilesim']:.2f}")
    for hh, o in g['tahmin_yuzde'].items(): ek(a, 'Detection probability predicted from height and type', f'height {hh}', '', f"scoria cone {o['koni']:.0f}%; lava dome {o['kubbe']:.0f}%", 'model without diameter')
    c, a = R['kaldera'], 'Caldera benchmarks'; EN = {'Kuvaterner': 'Quaternary', 'Kuvaterner öncesi': 'pre-Quaternary'}
    for ad, o in c['ilk_tur_merkez_siniri'].items(): gr, tl = ad.split(', '); ek(a, 'First round, difference in overlap rates', f"{EN[gr]}; centre within {'0.4 diameters or 9 km, whichever is larger (prespecified)' if tl == '9km' else '0.4 diameters'}", o['n'], f"{o['fark']:.2f} (95% CI {ar(o['aralik'])}); caldera {o['kaldera']:.2f}, control {o['kontrol']:.2f}")
    y = c['yineleme_hedefle_eslesme']
    for gr, ad in (('genc', 'younger than 2.6 Ma'), ('yasli', '2.6–70 Ma')): ek(a, 'Replication, windows in which a drawn structure overlaps the target', ad, '', f"caldera {oran(y[gr + '_P'])}; terrain control {oran(y[gr + '_C'])}; volcano {oran(y[gr + '_V'])}", 'dummy target in control and volcano windows')
    for ad, en in (('ilk tur, dönüştürülmüş', 'first round, transformed'), ('yineleme', 'replication'), ('iki tur', 'both rounds combined')): o = c['auc_farki_genc_yasli'][ad]; ek(a, 'Difference in AUC, young minus older calderas (caldera – terrain)', en, '', f"{o['fark']:.2f} (95% CI {ar(o['aralik'])})", 'pairs resampled within each age group')
    for km, o in c['tanima_esigi'].items():
        ek(a, 'Limit for counting a location as recognised', km, '', f"caldera windows recognised: young {oran(o['genc_P'])}, older {oran(o['yasli_P'])}; control windows: young {oran(o['genc_C'])}, older {oran(o['yasli_C'])}", 'transformed views of both rounds'); y = o['yasli_ikisi_de_taninmayan']
        ek(a, 'Older pairs with neither member recognised', km, y['n'], f"AUC {y['auc']:.2f} (95% CI {ar(y['aralik'])}); caldera higher in {y['ustun']}, tied in {y['esit']}", f"young pairs: {o['genc_ikisi_de_taninmayan']['n']}, caldera higher in all")
    for gr, ad in (('genc', 'younger than 2.6 Ma'), ('yasli', '2.6–70 Ma')): o = c['yas_grubu_ozeti'][gr]; ek(a, 'Medians of the caldera windows by age group', ad, o['n'], f"diameter {o['cap_km']} km; window width {o['pencere_km']} km; standard deviation of elevation {o['yukseklik_ss_m']:.0f} m; local relief {o['yerel_kabartma_m']:.0f} m; age {o['yas_My']} Ma", 'transformed views of both rounds')
    g = c['yas_regresyonu']; n = lambda o: f"{o['katsayi']:+.1f} (p {'< 0.001' if o['p'] < .001 else '= ' + format(o['p'], '.2f')})".replace('-', '−')
    ek(a, 'Regression of the window score of calderas', 'log10 age', g['n'], f"age {n(g['yas']['yas'])}; R² {g['yas']['r2']}", 'points per tenfold increase; robust standard errors'); ek(a, 'Regression of the window score of calderas', 'log10 age and recognition', g['n'], f"age {n(g['yas_tanima']['yas'])}; recognised {n(g['yas_tanima']['t'])}; R² {g['yas_tanima']['r2']}")
    y = g['yas_tanima_cap_engebe']; ek(a, 'Regression of the window score of calderas', 'log10 age, recognition, log10 diameter and log10 ruggedness', g['n'], f"age {n(y['yas'])}; recognised {n(y['t'])}; diameter {n(y['lD'])}; ruggedness {n(y['le'])}; R² {y['r2']}", 'ruggedness: standard deviation of elevation plus 5 m')
    for ad, en in (('yaş oranı en çok 2', 'ages differ by no more than a factor of 2'), ('yaş oranı en çok 1,5', 'ages differ by no more than a factor of 1.5')): o = c['yakin_yasli_ciftler'][ad]; ek(a, 'Older caldera – older volcano, pairs of similar age', en, o['n'], f"AUC {o['auc']:.2f} (95% CI {ar(o['aralik'])}); caldera higher in {o['ustun']}", f"median age: calderas {o['ortanca_yas_kaldera']} Ma, volcanoes {o['ortanca_yas_yanardag']} Ma")
    o = D[(D.kiyas == 'yaşlı kaldera–yaşlı yanardağ') & (D.kume == 'yalnız ilk turun kalderaları')].iloc[0]; ek(a, 'Older caldera – older volcano, calderas of the first round only', 'centres taken directly from the database', int(o.n), f"AUC {o.auc:.2f} (95% CI {o.auc_alt:.2f}–{o.auc_ust:.2f}); caldera higher in {o.dogru:.0f}")
    y = c['eski_kiyasta_ortalama_pencere_puani']; ek(a, 'Older caldera – older volcano, mean score', 'calderas; volcanoes', 48, f"{y['kaldera']}; {y['yanardag']}", 'mean of three views per site')
    DE = {'ilk tur, özgün yön': 'first round, original orientation', 'ilk tur, dönüştürülmüş': 'first round, transformed', 'yineleme': 'replication', 'iki tur': 'both rounds combined'}; KE = {'kaldera–arazi': 'caldera – terrain', 'yalnız veritabanı kalderaları': 'caldera – terrain, database calderas only'}
    for o in T[T.esit > 0].itertuples(): ek(a, 'Pairs with ties (Table 3)', f'{DE[o.deney]}; {KE[o.kiyas]}; 2.6–70 Ma', o.n, f"caldera higher {o.ustun}, tied {o.esit}, lower {o.yenik}; sign test on untied pairs p = {o.p_isaret:.3f}; prespecified script p = {o.p_betik:.3f}", 'the script entered a tie as half a win and truncated the sum')
    a = 'Proposed calderas in Cappadocia'
    for ad, en in (('yedi yer', 'seven sites'), ('iki sayısal aday çıkınca', 'without the two numerical candidates'), ('Keçikalesi de çıkınca', 'without the numerical candidates and Keçikalesi')): o = R['kapadokya'][ad]; ek(a, 'Overlap in at least three of four views', en, '', f"proposed sites {oran(o['oneri'])}; random sites {oran(o['rastgele'])}; Fisher's exact test p = {o['p']:.3f}", 'the diameters of the random sites were not redrawn')
    a = 'Terrain model'; o = K['ortusme']; ek(a, 'Overlap of neighbouring tiles', f"{o['km2']} km²", '', f"largest difference {o['en_buyuk_m']:.3f} m"); y = K['glo30']
    ek(a, 'Difference from Copernicus GLO-30 across tile transitions', f"{len(y['gecis'])} transitions", '', f"{min(y['gecis'].values()):.2f} to {max(y['gecis'].values()):.2f} m".replace('-', '−'), f"GLO-30 missing over {100 * y['glo30_bos_oran']:.0f}% of the survey area (south-eastern corner)"); u = K['cizgi_boyunca_basamak']['y']['uc_parcada_suren'][0]
    ek(a, 'Steps along lines of constant northing or easting', 'the only step persisting over three segments', '', f"{min(u['basamak_m']):.2f}–{max(u['basamak_m']):.2f} m over {3 * K['cizgi_boyunca_basamak']['y']['parca_km']:.0f} km", 'south-eastern corner of the survey area')
    for o in K['isaret']['cizgi']:
        if o['cizgi'] == 'karo gecisi': ek(a, 'Unmatched predictions near a tile transition', f"within {o['uzaklik_m']} m", o['kayitsiz_n'], f"{o['kayitsiz']} predictions; {o['beklenen']} expected from the share of area; p = {o['p_iki_yonlu']:.2f}")
    return pd.DataFrame(r)


def yaprak(k, ad, t, baslik, genis):
    w = k.create_sheet(ad); w['A1'] = baslik; w['A1'].font = Font(bold=True); w.append([]); w.append(list(t.columns))
    for r in t.itertuples(index=False): w.append([None if isinstance(v, float) and np.isnan(v) else v.item() if hasattr(v, 'item') else v for v in r])
    for h in w[3]: h.font = Font(bold=True); h.alignment = Alignment(wrap_text=True, vertical='top')
    for s in w.iter_rows(min_row=4):
        for h in s: h.alignment = Alignment(wrap_text=True, vertical='top')
    for i, c in enumerate(t.columns, 1): w.column_dimensions[get_column_letter(i)].width = genis.get(c, 13)
    w.freeze_panes = 'C4' if len(t.columns) > 8 else 'A4'


if __name__ == '__main__':
    A, B, C3, C4, C5 = s1(), s2(), s3(), s4(), s5(); T = YAYIN; T.mkdir(exist_ok=True)
    kisa = lambda v: v.replace('–', '-').replace('—', '-') if isinstance(v, str) else v; A, B, C3, C4, C5 = (t.map(kisa).rename(columns=kisa) for t in (A, B, C3, C4, C5))          # uzun ve orta çizgi kullanılmaz (kullanıcı kuralı, 25 Aralık 2026)
    for ad, t in (('S1', A), ('S2', B), ('S3', C3), ('S4', C4), ('S5', C5)): t.to_csv(T / f'ek_tablo_{ad}.csv', index=False, sep=';', encoding='utf-8-sig')
    k = Workbook(); w = k.active; w.title = 'Read me'
    for s in ('Supplementary Tables S1 to S5', 'Detecting volcanic vents and calderas in terrain images with a vision-language model: a regional survey of Cappadocia, Türkiye, and a global caldera benchmark', '',
              'Table S1. The 18 calderas older than 2.6 Ma used in the replication, with the sources of their centres, diameters and ages and the window scores (0-100) given by the model.',
              'Table S2. The 48 pairs of the comparison of older calderas with older volcanoes, with the sources of the volcano centres and ages and the mean scores (0-100) of the three views of each site.', '',
              'The lists were compiled for this study with the help of generative AI. Selection decisions were made without looking at images of the sites; the lists were not checked by a volcanologist.', '"No caldera mentioned" means that the sources listed do not mention a caldera; it does not show that a caldera is absent.',
              'The mean score of one caldera in Table S2 (Pastos Grandes) is the mean of two views, because one response failed the format check.', 'In the pairing the age of a volcano is the geometric mean of its minimum and maximum ages.', 'Database: worldwide collapse caldera database, version 4.0 (Geyer and Martí, 2008; Geyer et al., 2024). Volcanoes without calderas in Table S1: Global Volcanism Program (2026).', 'Web addresses were consulted in December 2026.', '',
              'Table S3. The 357 vents of the corrected inventory in the survey area, with the matching outcome (predictions scoring at least 35, matched one-to-one within 500 m). Vent data: Uslular et al. (2021).',
              'The vents of the supplementary table of the source are listed by name; their coordinates and dimensions are not redistributed. For the vents read from the map of the preprint, the position digitised for this study is given (WGS84), after the fit to the coordinates of the table; these positions are approximate.',
              'Table S4. Type assigned by the model against the type in the inventory. Rows: inventoried vents by type and the unmatched predictions; columns: type of the matched prediction, or not detected.',
              'Table S5. Additional analyses of the inventory, the regional survey, the caldera benchmarks, the proposed calderas in Cappadocia and the terrain model. All of them are post hoc, except the rows marked prespecified.'): w.append([s])
    w['A1'].font = Font(bold=True, size=13); w.column_dimensions['A'].width = 130
    for h in w['A']: h.alignment = Alignment(wrap_text=True, vertical='top')
    u = {'Name in the source table': 22, 'Type label in the source table': 18, 'Volcanic field (nearest rectangle)': 24, 'Type in the inventory': 16, 'Type of the map symbol': 14, 'Type assigned by the model': 18, 'Note': 60, 'Part': 22, 'Analysis': 46, 'Subset or setting': 50, 'Result': 90, 'Caldera': 20, 'Volcano': 24, 'Location': 18, 'Sources': 60, 'Centre source': 48, 'Age source': 48, 'Additional source': 40, 'Basis of centre and diameter': 48, 'Note on calderas and depressions': 48, 'Volcano type': 24, 'Volcano without caldera': 20}
    yaprak(k, 'Table S1', A, 'Table S1. Calderas older than 2.6 Ma used in the replication.', u); yaprak(k, 'Table S2', B, 'Table S2. Pairs of older calderas and older volcanoes.', u)
    yaprak(k, 'Table S3', C3, 'Table S3. Vent inventory used in the regional survey and matching outcome. Vent data: Uslular et al. (2021).', u); yaprak(k, 'Table S4', C4, 'Table S4. Type assigned by the model against the type in the inventory (numbers of vents and predictions).', dict(u, **{'Type in the inventory': 26}))
    yaprak(k, 'Table S5', C5, 'Table S5. Additional post hoc analyses.', dict(u, Note=56))
    C = YAYIN; k.properties.creator = 'Ahmet Ertuğrul Arık'; k.properties.title = 'Supplementary Tables S1 to S5'; k.save(C / 'Supplementary_Tables_S1_S5.xlsx')
    print(len(A), len(B), B['Type of centre source'].value_counts().to_dict(), B['Type of age source'].value_counts().to_dict()); print(A.iloc[:, :9].to_string()); print('eksik puan', A.isna().sum().sum(), B.isna().sum().sum()); print(B[['Volcano', 'Location', 'Volcano type', 'Minimum age (Ma)', 'Maximum age (Ma)']].to_string())
    pd.set_option('display.width', 250); pd.set_option('display.max_colwidth', 120); print(len(C3), C4.to_string(index=False)); print(C5.drop(columns='Note').to_string(index=False))
