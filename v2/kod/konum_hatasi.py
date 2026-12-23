"""CCDB merkezlerinin konum hatası: aynı yapının GVP numarasıyla bağımsız koordinat karşılaştırması."""
import sys
from sahalar import *
if __name__ == '__main__':
    d = katalog(); g = {}
    for f in GVP:
        for q in al(f)['features']:
            if q['geometry']: g[int(q['properties']['Volcano_Number'])] = q['geometry']['coordinates'][:2]
    d['no'] = pd.to_numeric(d['Global Volcanism ID'].astype(str).str.extract(r'(\d{6})')[0], errors='coerce')
    e = d[d.no.isin(list(g)) & d.lat.notna() & d.D.between(5, 45)].drop_duplicates('no').copy()
    e['km'] = [uzaklik(r.lon, r.lat, *g[int(r.no)]) for r in e.itertuples()]
    s = e.km[e.km < 60]
    print('n', len(s), 'ortanca %.1f  %%75 %.1f  %%90 %.1f km' % tuple(s.quantile([.5, .75, .9])), '| 60 km üstü (yanlış kayıt)', (e.km >= 60).sum())
    print('kaba koordinat hariç ortanca %.1f %%90 %.1f' % tuple(e[~e.kaba & (e.km < 60)].km.quantile([.5, .9])))
    e[['CALDERA', 'lat', 'lon', 'D', 'km']].sort_values('km').to_csv(SONUC / 'ccdb_konum_hatasi.csv', index=False, encoding='utf-8-sig')
