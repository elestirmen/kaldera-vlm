"""Volkan taraması çağrıları; gönderim düzeni opus.py'nin aynısı. python opus_volkan.py {tahmin,gonder} [--deneme] [--pilot] [--tavan USD]"""
import argparse, base64, json, random
import opus
V2 = opus.V2; N = opus.N; opus.ENCOK = 16000
GORUNUM = """The two aligned images show the same square terrain window, {km:g} km wide, {n} by {n} pixels ({m:.0f} m per pixel).
Image 1: elevation, low blue through green and tan to high pale brown, with hillshade lit from the upper left.
Image 2: local relief at two scales, blue below and burnt orange above the surroundings, steep ground darkened.
The window may be rotated or mirrored. Uniform grey patches are water or missing data; never use their outline as evidence."""
KUCUK = """

Task: mark every individual volcanic vent structure you can see in this window.
Types: scoria_cone (small steep cone, often with a summit crater or a breached side, typically 0.3 to 1.5 km across); lava_dome (steep-sided bulbous or flat-topped mound, often with a rough or lobate surface, typically 0.5 to 3 km across); maar (broad shallow crater cut into the surrounding surface or ringed by a low rim, tuff rings included); composite_volcano (large edifice several km across); caldera (volcanic collapse structure, at least 2 km across)."""
BUYUK = """

Task: mark every large volcanic structure in this window, at least 4 km across.
Types: composite_volcano (large edifice built by many eruptions, possibly old and dissected, usually with radial drainage); caldera (volcanic collapse structure, possibly old, eroded, breached or partly buried); dome_complex (cluster of overlapping domes forming one massif). Do not mark small single cones or domes."""
ORTAK = """
Mark overlapping or touching structures separately. Do not mark hills left by erosion, mesas and buttes, ridges, fault blocks, alluvial fans, landslides, settlement mounds, quarries, sinkholes or reservoirs.
Many windows contain no volcanic structure at all. An empty list is a normal and useful answer. Judge from landform only; do not try to identify the place.

structures: every structure you would give at least a 20 percent chance of being volcanic, at most 80. x, y: centre in pixels of the images as given (origin top left, x right, y down). diameter: mean basal diameter in pixels (for maar and caldera, rim to rim). score: integer 0 to 100, the probability that it is a volcanic structure of the kind asked for. evidence: at most ten words."""
def sema(t): return opus.nes(structures=dict(type='array', items=opus.nes(x=opus.S_, y=opus.S_, diameter=opus.S_, type=dict(type='string', enum=t), score=opus.M_, evidence=opus.T_)))
opus.TARAMA, opus.SEMA = GORUNUM + KUCUK + BUYUK + ORTAK, dict(tanima=opus.SEMA['tanima'], kucuk=sema(['scoria_cone', 'lava_dome', 'maar', 'composite_volcano', 'caldera']), buyuk=sema(['composite_volcano', 'caldera', 'dome_complex']))
YER = GORUNUM + opus.TANIMA[len(opus.GORUNUM):]                            # 24 pencerede yer sorusu; model bölgeyi tanıyor mu
def govde(kol, kod):
    o = L[kod]; b = 'tanima' if kol == 'T' else o['boy']; b64 = lambda f: base64.b64encode(f.read_bytes()).decode()
    g = [dict(type='image', source=dict(type='base64', media_type='image/jpeg', data=b64(V2 / 'veri/volkan' / f'{kod}_{v}.jpg'))) for v in ('height', 'local')]
    t = (YER if kol == 'T' else GORUNUM + dict(kucuk=KUCUK, buyuk=BUYUK)[b] + ORTAK).format(km=o['w'] / 1000, n=N, m=o['w'] / N)
    return dict(model=opus.MODEL, max_tokens=opus.ENCOK, output_config=dict(effort=opus.EFOR, format=dict(type='json_schema', schema=opus.SEMA[b])), messages=[dict(role='user', content=g + [dict(type='text', text=t)])])
def denetle(kol, s):
    if kol == 'T': return s
    assert len(s['structures']) <= 80
    for c in s['structures']: assert 0 < c['diameter'] <= 2 * N and 0 <= c['score'] <= 100 and -N / 4 <= c['x'] <= 1.25 * N and -N / 4 <= c['y'] <= 1.25 * N
    return s
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('is_', choices=['tahmin', 'gonder']); a.add_argument('--deneme', action='store_true'); a.add_argument('--pilot', action='store_true'); a.add_argument('--tavan', type=float); a = a.parse_args()
    ad = 'volkan_deneme' if a.deneme else 'volkan_pencere'; L = {o['kod']: o for o in json.loads((V2 / f'sonuc/{ad}.json').read_text('utf8'))}
    J = [('V', k) for k in sorted(L)]; J += [] if a.deneme else [('T', k) for k in random.Random(46).sample([k for k in sorted(L) if L[k]['boy'] == 'kucuk'], 24)]; opus.isler = lambda: random.Random(45).sample(J, len(J)); opus.govde, opus.denetle = govde, denetle; opus.CIK = V2 / ('sonuc/opus_volkan_deneme' if a.deneme else 'sonuc/opus_volkan'); opus.DEFTER = opus.CIK / 'defter.json'
    opus.tahmin() if a.is_ == 'tahmin' else opus.gonder(a.tavan, a.pilot)
