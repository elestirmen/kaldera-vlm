"""Yineleme kolları: D (kaldera sorusu) ve TD (yer sorusu), opus.py'nin gönderim düzeni ve istemiyle. python opus_yineleme.py {tahmin,gonder} [--pilot]"""
import base64, json, random, sys
import opus
V2 = opus.V2; L = {o['kod']: o for o in json.loads((V2 / 'sonuc/yineleme_pencere.json').read_text('utf8'))}
def isler(): J = [(k, o) for o in L for k in ('D', 'TD')]; return random.Random(43).sample(J, len(J))
def govde(kol, kod):
    b64 = lambda f: base64.b64encode(f.read_bytes()).decode(); t = (opus.TANIMA if kol == 'TD' else opus.TARAMA).format(km=round(L[kod]['w'] / 1000, 1), n=opus.N, isik='upper left')
    assert '(40 m per pixel)' in t; t = t.replace('(40 m per pixel)', f"({L[kod]['w'] / opus.N:.0f} m per pixel)")
    g = [dict(type='image', source=dict(type='base64', media_type='image/jpeg', data=b64(V2 / 'veri/yineleme/goruntu' / f'{kod}_{v}.jpg'))) for v in ('height', 'local')]
    return dict(model=opus.MODEL, max_tokens=opus.ENCOK, output_config=dict(effort=opus.EFOR, format=dict(type='json_schema', schema=opus.SEMA['tanima' if kol == 'TD' else 'tarama'])),
                messages=[dict(role='user', content=g + [dict(type='text', text=t)])])
eski = opus.denetle; opus.denetle = lambda kol, s: eski('T' if kol == 'TD' else 'O', s)
opus.isler, opus.govde = isler, govde; opus.CIK = V2 / 'sonuc/opus_yineleme'; opus.DEFTER = opus.CIK / 'defter.json'
if __name__ == '__main__': opus.tahmin() if sys.argv[1:] == ['tahmin'] else opus.gonder(None, '--pilot' in sys.argv)
