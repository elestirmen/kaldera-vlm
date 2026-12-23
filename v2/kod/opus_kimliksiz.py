"""Ek 4 kolları (D, TD, TC, TA) opus.py'nin gönderim düzeniyle. python opus_kimliksiz.py {tahmin,gonder}"""
import base64, json, random, sys
import opus
V2 = opus.V2; P = json.loads((V2 / 'sonuc/pencereler.json').read_text('utf8')); D = {o['kod']: o for o in json.loads((V2 / 'sonuc/kimliksiz.json').read_text('utf8'))}
def isler():
    L = [(k, o) for o in D for k in ('D', 'TD')] + [('TC' if o['tur'] == 'C' else 'TA', o['kod']) for o in P]; return random.Random(41).sample(L, len(L))
def govde(kol, kod):
    b64 = lambda f: base64.b64encode(f.read_bytes()).decode(); d = kol in ('D', 'TD'); kl, ek = (V2 / 'veri/kimliksiz', '') if d else (opus.GOR, '_ayna' if kol == 'TA' else '')
    t = (opus.TANIMA if kol[0] == 'T' else opus.TARAMA).format(km=round(D[kod]['w'] / 1000, 1) if d else opus.KM, n=opus.N, isik='upper right' if kol == 'TA' else 'upper left')
    if d: assert '(40 m per pixel)' in t; t = t.replace('(40 m per pixel)', f"({D[kod]['w'] / opus.N:.0f} m per pixel)")
    g = [dict(type='image', source=dict(type='base64', media_type='image/jpeg', data=b64(kl / f'{kod}_{v}{ek}.jpg'))) for v in ('height', 'local')]
    return dict(model=opus.MODEL, max_tokens=opus.ENCOK, output_config=dict(effort=opus.EFOR, format=dict(type='json_schema', schema=opus.SEMA['tanima' if kol[0] == 'T' else 'tarama'])),
                messages=[dict(role='user', content=g + [dict(type='text', text=t)])])
eski = opus.denetle; opus.denetle = lambda kol, s: eski('T' if kol[0] == 'T' else 'O', s)
opus.isler, opus.govde = isler, govde; opus.CIK = V2 / 'sonuc/opus_kimliksiz'; opus.DEFTER = opus.CIK / 'defter.json'
if __name__ == '__main__': opus.tahmin() if sys.argv[1:] == ['tahmin'] else opus.gonder(None, '--pilot' in sys.argv)
