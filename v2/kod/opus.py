"""Kör Opus 5.6 kolları (O, OA, T ve Kapadokya) Message Batches ile. Python: anaconda3/envs/archeo (anthropic SDK kurulu).

  python opus.py tahmin                      ağ yok; iş sayısı ve maliyet tahmini
  python opus.py gonder --pilot              ilk 10 iş; ölçülen maliyetle yeni tahmin yazar
  python opus.py gonder                      kalan işler; yarıda kalırsa aynı komut kaldığı yerden sürer
  ... --tavan 20                             isteğe bağlı harcama sınırı (USD)

Kimlik sırası: ANTHROPIC_API_KEY ortam değişkeni; yoksa KALDERA_ENV'in gösterdiği ya da ~/.kaldera.env dosyası. Anahtar hiçbir çıktıya yazılmaz.
Tavan verilirse kesindir: her parti, bütün yanıtlar max_tokens'a dayansa bile tavanı aşmayacak büyüklükte gönderilir.
Modele yalnız görüntüler ve aşağıdaki istem gider; pencere kodu, yer adı, koordinat ve sınıf gitmez.
Red (refusal) olursa başka modele düşülmez, çünkü deney tek modeli ölçer; red ayrı sayılır."""
import argparse, base64, hashlib, json, os, random, sys, time
from pathlib import Path
V2 = Path(__file__).resolve().parents[1]; GOR = V2 / 'veri/goruntu'; CIK = V2 / 'sonuc/opus'; DEFTER = CIK / 'defter.json'
MODEL, EFOR, ENCOK, N, KM = 'claude-opus-5-6', 'high', 32000, 1512, 60.48
GIR, CIKTI = 2.0, 10.0                     # USD / milyon token, parti fiyatı (standart 4 / 20'nin yarısı; fiyat sayfası 22 Aralık 2026'da okundu)
ONCEKI = dict(girdi=6800, cikti=1500)      # ilk çalışmanın iki görüntülü çağrılarından yuvarlanmış ortalama

GORUNUM = """The two aligned images show the same square terrain window, {km:g} km wide, {n} by {n} pixels (40 m per pixel).
Image 1: elevation, low blue through green and tan to high pale brown, with hillshade lit from the {isik}.
Image 2: local relief at two scales, blue below and burnt orange above the surroundings, steep ground darkened.
Uniform grey patches are water or missing data; never use their outline as evidence."""
TARAMA = GORUNUM + """

Task: decide whether the window contains a caldera (a volcanic collapse structure at least 5 km across), possibly old, eroded, breached or partly buried, and outline it.
A depression is not required. Old calderas can survive as a central or resurgent dome with a surrounding moat, an arcuate or annular drainage pattern, an incomplete ring of hills, a ring of lava domes, or inverted relief where resistant fill now stands high.
Weigh the alternatives: tectonic basins, erosional amphitheatres, single volcanic cones and their summit craters, plutons, folds, salt structures, impacts, karst and drainage bends.
Many windows contain no caldera at all. An empty candidate list is a normal and useful answer. Judge from landform only; do not try to identify the place.

window_score: integer 0 to 100, how strongly the landforms in this window suggest a caldera (0 nothing, 100 unmistakable). It is used only to rank windows, so use the whole range.
candidates: at most three, strongest first. x, y, major, minor in pixels of the images as given (origin top left, x right, y down); major and minor are full axis lengths of the outer margin; angle is the major axis clockwise from the x axis in degrees; score is 0 to 100 on the same scale as window_score.
form: the main expression. evidence and against: one short, concrete sentence each."""
TANIMA = GORUNUM + """

Task: name the place if you can recognise it. Give your best guess of the feature or region, the country, and approximate latitude and longitude of the window centre in decimal degrees. confidence: integer 0 to 100. If you do not recognise it, still give the best guess you have, with low confidence."""
nes = lambda **k: dict(type='object', properties=k, required=list(k), additionalProperties=False)
M_, T_, S_ = dict(type='integer'), dict(type='string'), dict(type='number')
FORM = dict(type='string', enum=['depression', 'dome_and_moat', 'arcuate_drainage', 'partial_ring', 'dome_ring', 'inverted_relief', 'other'])
SEMA = dict(tarama=nes(window_score=M_, candidates=dict(type='array', items=nes(x=S_, y=S_, major=S_, minor=S_, angle=S_, score=M_, form=FORM, evidence=T_, against=T_))),
            tanima=nes(place=T_, country=T_, latitude=S_, longitude=S_, confidence=M_))

def isler():
    P = json.loads((V2 / 'sonuc/pencereler.json').read_text('utf8')); K = json.loads((V2 / 'sonuc/kapadokya_pencereler.json').read_text('utf8'))
    r = random.Random(20261222); kar = lambda L: r.sample(L, len(L)); kod, poz, kap = [o['kod'] for o in P], [o['kod'] for o in P if o['tur'] == 'P'], [k['kod'] for k in K]
    return [('O', k) for k in kar(kod)] + [(a, k) for a, k in kar([('OA', k) for k in kod] + [('T', k) for k in poz] + [(a, k) for k in kap for a in ('O', 'OA')])]

def govde(kol, kod):
    ayna = kol == 'OA'; b64 = lambda f: base64.b64encode(f.read_bytes()).decode()
    g = [dict(type='image', source=dict(type='base64', media_type='image/jpeg', data=b64(GOR / f"{kod}_{v}{'_ayna' if ayna else ''}.jpg"))) for v in ('height', 'local')]
    t = (TANIMA if kol == 'T' else TARAMA).format(km=KM, n=N, isik='upper right' if ayna else 'upper left')
    return dict(model=MODEL, max_tokens=ENCOK, output_config=dict(effort=EFOR, format=dict(type='json_schema', schema=SEMA['tanima' if kol == 'T' else 'tarama'])),
                messages=[dict(role='user', content=g + [dict(type='text', text=t)])])

def denetle(kol, s):
    if kol == 'T': return s
    assert 0 <= s['window_score'] <= 100 and len(s['candidates']) <= 3
    for c in s['candidates']: assert 0 < c['minor'] <= c['major'] <= 3 * N and 0 <= c['score'] <= 100 and -N / 2 <= c['x'] <= 1.5 * N and -N / 2 <= c['y'] <= 1.5 * N
    return s

def yukle(): return json.loads(DEFTER.read_text('utf8')) if DEFTER.exists() else dict(partiler=[], istem=None)
def sakla(d): CIK.mkdir(parents=True, exist_ok=True); g = DEFTER.with_suffix('.gecici'); g.write_text(json.dumps(d, indent=1, ensure_ascii=False), 'utf8'); g.replace(DEFTER)
def yanitlar(): return {f.stem: json.loads(f.read_text('utf8')) for f in (CIK / 'yanit').glob('*.json')}
def usd(u): return ((u['input_tokens'] + 1.25 * (u.get('cache_creation_input_tokens') or 0) + .1 * (u.get('cache_read_input_tokens') or 0)) * GIR + u['output_tokens'] * CIKTI) / 1e6

def tahmin():
    Y = yanitlar(); kalan = [i for i in isler() if '-'.join(i) not in Y]; h = sum(y['usd'] for y in Y.values()); bir = h / len(Y) if Y else (ONCEKI['girdi'] * GIR + ONCEKI['cikti'] * CIKTI) / 1e6
    print(f"iş {len(isler())}, tamam {len(Y)}, harcanan {h:.2f} USD; çağrı başına {'ölçülen' if Y else 'önceki çalışmadan tahmini'} {bir:.4f} USD; kalan {len(kalan)} iş ≈ {bir * len(kalan):.2f} USD")
    print({k: sum(a == k for a, _ in kalan) for k in ('O', 'OA', 'T')}, '(O ve OA, 15 Kapadokya penceresini içerir)')

def topla(c, d, p):
    while (b := c.messages.batches.retrieve(p['id'])).processing_status != 'ended': print('bekleniyor', p['id'], b.request_counts.processing, flush=True); time.sleep(30)
    (CIK / 'yanit').mkdir(parents=True, exist_ok=True); p['hata'] = {}
    for r in c.messages.batches.results(p['id']):
        kol, kod = r.custom_id.split('-')
        if r.result.type != 'succeeded': p['hata'][r.custom_id] = r.result.type; continue
        m = r.result.message; u = m.usage.model_dump(); k = dict(kol=kol, kod=kod, parti=p['id'], ileti=m.id, model=m.model, bitis=m.stop_reason, usd=usd(u), kullanim=u, sonuc=None)
        k['ham'] = ''.join(x.text for x in m.content if x.type == 'text')
        try: k['sonuc'] = denetle(kol, json.loads(k['ham'])) if m.stop_reason == 'end_turn' else None
        except (ValueError, KeyError, AssertionError) as e: k['gecersiz'] = repr(e)      # yanıt saklanır, yeniden istenmez; eksik sayılır
        (CIK / 'yanit' / (r.custom_id + '.json')).write_text(json.dumps(k, indent=1, ensure_ascii=False), 'utf8')
    p['durum'] = 'bitti'; sakla(d)

def kimlik():
    if os.getenv('ANTHROPIC_API_KEY'): return {}
    f = Path(os.getenv('KALDERA_ENV') or Path.home() / '.kaldera.env')
    if not f.is_file(): sys.exit(f'API kimliği yok: ANTHROPIC_API_KEY tanımlı değil, {f} bulunamadı.')
    v = dict(s.strip().split('=', 1) for s in f.read_text('utf-8-sig').splitlines() if '=' in s and not s.lstrip().startswith('#')); v = {a.strip(): b.strip().strip('"\'') for a, b in v.items()}
    if not v.get('ANTHROPIC_API_KEY'): sys.exit(f'{f} içinde ANTHROPIC_API_KEY satırı yok.')
    w = v.get('ANTHROPIC_WORKSPACE_ID'); return dict(api_key=v['ANTHROPIC_API_KEY'], **(dict(default_headers={'anthropic-workspace-id': w}) if w else {}))

def gonder(tavan, pilot):
    import anthropic
    try: c = anthropic.Anthropic(**kimlik()); c.models.retrieve(MODEL)            # ücretsiz; kimlik sorunu deftere yazılmadan görülür
    except (TypeError, anthropic.AnthropicError) as e: sys.exit(f'API kimliği kullanılamadı ({type(e).__name__} {getattr(e, "status_code", "")}).')
    d = yukle(); oz = hashlib.sha256(json.dumps([TARAMA, TANIMA, SEMA, MODEL, EFOR, ENCOK], sort_keys=True).encode()).hexdigest()
    if d['istem'] not in (None, oz): sys.exit('İstem ya da ayar ilk gönderimden sonra değişmiş; yeni bir çıktı klasörü kullanın.')
    d['istem'] = oz; en = (8500 * GIR + ENCOK * CIKTI) / 1e6
    for p in d['partiler']:
        if p['durum'] == 'gonderiliyor': sys.exit(f"Yanıtı alınmamış gönderim var ({p['zaman']}). Konsoldaki parti listesinden kimliğini deftere yazın ya da kaydı silin; çifte ücreti önlemek için durdum.")
        if p['durum'] == 'acik': topla(c, d, p)
    while True:
        Y = yanitlar(); hata = {k for p in d['partiler'] for k in p.get('hata', {})}; h = sum(y['usd'] for y in Y.values())
        kalan = [i for i in isler() if '-'.join(i) not in Y and sum('-'.join(i) in p['isler'] for p in d['partiler']) < 2]      # hata veren iş bir kez yinelenir
        n = min(len(kalan), int((tavan - h) / en) if tavan else 60, 10 if pilot else 60)
        if n < 1: break
        parca = kalan[:n]; p = dict(durum='gonderiliyor', zaman=time.strftime('%Y-%m-%dT%H:%M:%S'), isler=['-'.join(i) for i in parca]); d['partiler'].append(p); sakla(d)
        try: b = c.messages.batches.create(requests=[dict(custom_id='-'.join(i), params=govde(*i)) for i in parca])
        except anthropic.APIStatusError as e: d['partiler'].remove(p); sakla(d); sys.exit(f'Gönderilmedi: {e.status_code} {e.message}')
        p.update(durum='acik', id=b.id); sakla(d); print('parti', b.id, n, 'iş', flush=True); topla(c, d, p)
        if pilot: break
    tahmin(); g = [k for k, y in yanitlar().items() if not y['sonuc']]; print('geçersiz ya da reddedilen yanıt', len(g), g[:10], '| hata', len({k for p in d['partiler'] for k in p.get('hata', {})}))

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('is_', choices=['tahmin', 'gonder']); a.add_argument('--tavan', type=float); a.add_argument('--pilot', action='store_true'); a = a.parse_args()
    if a.is_ == 'tahmin': tahmin()
    else: gonder(a.tavan, a.pilot)
