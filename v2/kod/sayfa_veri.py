"""web/ klasöründeki sayfanın görüntü ve veri dosyalarını sonuc/ altındaki çıktılardan üretir. Kimliksiz kol bitmemişse o alanlar boş kalır."""
import random, sys
import numpy as np, pandas as pd
from PIL import Image
from ortak import *
import opus, analiz_opus as A
from kapadokya import B
WEB = V2 / 'web'; G, DV = WEB / 'g', WEB / 'data'; G.mkdir(parents=True, exist_ok=True); DV.mkdir(exist_ok=True)
sak = lambda d, ad: (DV / ad).write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':'), default=lambda v: v.item()), 'utf8')
oku_csv = lambda f: pd.read_csv(SONUC / f, encoding='utf-8-sig')
Y = opus.yanitlar(); L = al(SONUC / 'pencereler.json'); kim = SONUC / 'opus_kimliksiz'
YK = {f.stem: al(f) for f in (kim / 'yanit').glob('*.json')} if (kim / 'yanit').exists() else {}
KIM = {o['kod']: o for o in al(SONUC / 'kimliksiz.json')} if (SONUC / 'kimliksiz.json').exists() else {}
son = lambda q, k: (q.get(k) or {}).get('sonuc')
def km(o, s):
    lo, la = cevir(o['epsg'], 4326).transform(o['x'], o['y']); a, b, c, d = np.radians([la, s['latitude'], lo, s['longitude']])
    return 12742 * np.arcsin(np.sqrt(np.sin((b - a) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin((d - c) / 2) ** 2))
KISA = {'Aso  IV (fourth cycle)': 'Aso IV', 'Mc Dermitt caldera complex': 'McDermitt', 'Chinati Mountains Caldera': 'Chinati Dağları', 'Tengger, Ngadisari': 'Tengger', 'Somma-Vesuvius III': 'Somma-Vezüv III'}

def oyun():
    s = oku_csv('sayisal_puan.csv'); s = s[(s.kol == 'S2') & (s.tol == '9km')].set_index(['saha', 'tur']).pencere; g = random.Random(4); C = {}
    for o in L: C.setdefault(o['saha'], {})[o['tur']] = o
    out = []
    for sid, c in C.items():
        if sid == 'K029': continue          # Ranau: katalog konumu GVP'den 57 km uzakta, pencerede kaldera yok
        w = {}
        for t in 'PC':
            o = c[t]; y = son(Y, 'O-' + o['kod']); d = son(YK, 'D-' + o['kod'])
            w[t] = dict(k=o['kod'], o=y['window_score'], d=d and d['window_score'], s2=round(100 * s[sid, t]), e=[[round(q[k]) for k in ('x', 'y', 'major', 'minor', 'angle', 'score')] + [q['form'], q['evidence'], q['against']] for q in y['candidates']])
        o = c['P']; lo, la = cevir(o['epsg'], 4326).transform(o['x'] + (o['hx'] - N / 2) * 40, o['y'] - (o['hy'] - N / 2) * 40); t = son(Y, 'T-' + o['kod'])
        out.append(dict(id=sid, ad=KISA.get(o['ad'], o['ad']), ma=o['ma'], D=round(o['D'] / 1000, 1), g=o['grup'], h=[round(o['hx']), round(o['hy'])], la=round(la, 2), lo=round(lo, 2), P=w['P'], C=w['C'], yer=t['place'], ulke=t['country'], guven=t['confidence'], km=round(km(o, t), 2), sol=g.choice('PC'), kay={'K039': 14, 'K034': 9}.get(sid)))
    a, b = ([o for o in out if (o['g'] in ('G1', 'G2')) == q] for q in (True, False)); g.shuffle(a); g.shuffle(b); sira = []
    while a or b: sira += [a.pop()] if a else []; sira += [b.pop()] if b else []
    sira.sort(key=lambda o: o['id'] != 'K041')          # ilk çift: Suswa, konumu doğru ve biçimi açık
    sak(sira, 'oyun.json'); return sira

def gorsel(n=880):
    for o in al(DV / 'dunya.json')['saha']:      # üst satır kaldera, alt satır kontrol; solda yükselti, sağda yerel rölyef
        f = G / f"{o['id']}.webp"
        if f.exists(): continue
        c = Image.new('RGB', (2 * n, 2 * n))
        for j, t in enumerate('PC'):
            for i, v in enumerate(('height', 'local')): c.paste(Image.open(VERI / f"goruntu/{o[t]['k']}_{v}.jpg").resize((n, n), Image.LANCZOS), (i * n, j * n))
        c.save(f, 'WEBP', quality=76, method=5)

def ezber():
    satir = lambda o, s, ek: dict(ad=KISA.get(o['ad'], o['ad']), ma=o['ma'], tur=o['tur'], km=round(max(.03, km(o, s)), 2), yer=s['place'], guven=s['confidence'], **ek)
    P = {o['kod']: o for o in L}; out = dict(T=[], TA=[], TC=[], TD=[])
    for k, o in P.items():
        if (s := son(Y, 'T-' + k)): out['T'].append(satir(o, s, dict(k=k)))
        for kol in ('TA', 'TC', 'TD'):
            if (s := son(YK, f'{kol}-{k}')): out[kol].append(satir(KIM[k] if kol == 'TD' else o, s, dict(k=k)))
    out['ornek'] = ['P009', 'P121', 'P080', 'P113', 'P089']
    for k in out['ornek']:
        for ek, kl in (('t', 'goruntu'), ('d', 'kimliksiz')): Image.open(VERI / f'{kl}/{k}_height.jpg').resize((840, 840), Image.LANCZOS).save(G / f'{k}_{ek}.webp', 'WEBP', quality=78, method=5)
    sak(out, 'ezber.json')

NOT = {'Genç Acıgöl': 'Bölgedeki en güçlü yüzey izi. Opus dört kimliksiz görünümün dördünde de işaretledi. Ortalama puanı 77; penceresine önerilen bir kaldera girmeyen 12 rastgele yerde en yüksek ortalama 34,5. Ancak dört görünümde de nereye baktığını biliyordu.',
       'Nevşehir–Acıgöl': 'Pencere puanı yüksek, ama Opus’un çizdiği yapı çoğunlukla onun batı kenarındaki genç Acıgöl kalderası. Daha büyük ve eski yapıya ait ayrı bir iz çıkmadı. Yayınlar da onu gömülü sayıyor.',
       'Derinkuyu': 'Dört kimliksiz görünümün yalnız birinde işaretlendi. Pencere puanı yine de yüksek, çünkü üç görünümde en yüksek puanı pencereye giren Güzelyurt ya da Çiftlik’teki yapı aldı. Öneri zaten yüzey biçimine değil, graviteye ve manyetik dokuya dayanıyor. Kızılkaya döküntüsünün ekseni buradan geçiyor.',
       'Çiftlik': 'Her kimliksiz görünümde önerilen konum ve boyutta bir yapı çizildi, ama düşük puanla (ortalama 35,8). Bu bir kaldera kanıtı değil: yer bir havzayla çakışıyor ve çizilen yapının çökme mi, aşınma ya da tektonik kökenli bir çanak mı olduğu puandan anlaşılmıyor. Bölge taramasında eşiğin altında kalan 30,5 puanla kaldera olarak işaretlendi. Kızılkaya döküntüsünün ekseninden 13,7 km sapıyor.',
       'Güzelyurt': 'Biçim ölçüsünde bölgenin ortalamasını belirgin geçen tek yer; Opus da her kimliksiz görünümde önerilen konum ve boyutta bir yapı çizdi (ortalama puan 40,8). Bu düzey kaldera kanıtı sayılmaz: yaşlı yanardağ kıyasında kalderasız yanardağlar ortalama 37 aldı. Arazi de merkezden dışa doğru sürekli alçalıyor: yakalanan şey bir çökme çukuru değil, Şahinkalesi yükseltisi. Bölge taramasında 2,8 km yakınına kaldera değil, büyük yanardağ işaretlendi (67 puan). Tezdeki akış yönleri de bu kaynağı desteklemiyor, dışlamıyor da; öneri graviteye ve breşe dayanıyor.',
       'Misli': 'Ne Opus ne biçim ölçüsü burada bir yapı gösteriyor. Kızılkaya döküntüsünün ekseninden de 15,2 km sapıyor.',
       'Keçikalesi': 'Her kimliksiz görünümde işaretlendi, ama düşük puanla (ortalama 23,8). Bölge taramasında 36 puanla kaldera olarak işaretlendi; 1,9 km yakınındaki 9 km çaplı yapıya ise büyük yanardağ dendi (64 puan). Yayımlanan çap kıyasın 5 km alt sınırından küçük olduğu için 5 km’ye yükseltilerek sınandı.',
       'M001': 'İlk taramanın A adayı. Geniş özgün pencerelerde hiç işaretlenmedi, yakın kimliksiz görünümlerin dördünde işaretlendi (ortalama puan 31). Bu bir kaldera kanıtı değil: yer zaten arazinin biçimine bakılarak seçilmişti ve puanı düşük. Bölge taramasında aynı yere kaldera değil, büyük yanardağ dendi (87 puan).',
       'M002': 'İlk taramanın A adayı. Opus her seferinde aynı yapıyı çiziyor (ortalama puan 33). Bu, yapının belirgin olduğunu gösterir, kaldera olduğunu göstermez: yer zaten arazinin biçimine bakılarak seçilmişti ve bölge taramasında aynı yere büyük yanardağ dendi (81 puan). Yeni bir yer değil: bilinen Hamurcu (Susuzdağ) yanardağı, bir yayında kaldera diye de geçiyor (Özyavaş 2020).'}

def harita():
    M = 4256; cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2; z = np.load(VERI / 'kapadokya_40m.npy'); z = np.where(su(z), np.nan, z).astype('float32')
    r0, r1 = int(M / 2 - (B[3] - cy) / 40), int(M / 2 + (cy - B[2]) / 40)
    for v in ('height', 'local'):
        if not (G / f'kapadokya_{v}.webp').exists(): Image.fromarray(ciz(z, 40, v)[r0:r1]).resize((2600, round(2600 * (B[3] - B[2]) / (B[1] - B[0]))), Image.LANCZOS).save(G / f'kapadokya_{v}.webp', 'WEBP', quality=78, method=5)
    X = lambda x, y: [round((x - B[0]) / 1000, 2), round((B[3] - y) / 1000, 2)]          # km, sol üstten
    K = al(SONUC / 'kapadokya_pencereler.json'); E = []; puan = oku_csv('opus/kapadokya.csv').set_index('oneri')
    for p in K:
        for kol in ('O', 'OA'):
            for c in son(Y, f"{kol}-{p['kod']}")['candidates']:
                x, a = (N - 1 - c['x'], -c['angle']) if kol == 'OA' else (c['x'], c['angle'])
                E.append(X(p['x'] + (x - N / 2) * 40, p['y'] - (c['y'] - N / 2) * 40) + [round(c['major'] * .04, 1), round(c['minor'] * .04, 1), round(a), c['score'], c['form']])
    d = A.tablo(Y); g = np.random.default_rng(11); o = oku_csv('kapadokya_oneriler.csv'); ON = []
    def ort(x, y, D):
        R = []
        for p in K:
            hx, hy = N / 2 + (x - p['x']) / 40, N / 2 - (y - p['y']) / 40
            if min(hx, hy, N - hx, N - hy) * 40 < 10000: continue
            R += [A.hedef(son(Y, f"{kol}-{p['kod']}"), hx, hy, D, max(.4 * D, 9000), kol == 'OA') for kol in ('O', 'OA')]
        return np.mean(R) if R else np.nan
    for r in o.itertuples():
        D = r.D_km * 1000; bos = np.array([ort(g.uniform(B[0] + 8e3, B[1] - 8e3), g.uniform(B[2] + 8e3, B[3] - 8e3), D) for _ in range(1000)]); bos = bos[np.isfinite(bos)]; h = ort(r.x, r.y, D)
        k = [q for q in KIM.values() if q['ad'] == r.oneri and q['grup'] == 'Z']; ds = [(son(YK, 'D-' + q['kod']), son(YK, 'TD-' + q['kod']), q) for q in k]; ds = [t for t in ds if t[0]]
        ON.append(dict(ad=r.oneri, birim=r.birim if isinstance(r.birim, str) else '', day=r.dayanak, xy=X(r.x, r.y), D=r.D_km, s2=r.S2, s2p=r.S2_bolgede_p, o=round(h, 1), ob=float(puan.isabet_orani[r.oneri]), bak=int(puan.bakis[r.oneri]), op=round((np.sum(bos >= h) + 1) / (len(bos) + 1), 3),
            dk=[t[0]['window_score'] for t in ds], dt=[bool(t[1]) and km(t[2], t[1]) <= 150 for t in ds]))
    ras = [[q['ad'], son(YK, 'D-' + k)['window_score'], int(bool(son(YK, 'TD-' + k)) and km(q, son(YK, 'TD-' + k)) <= 150)] for k, q in KIM.items() if q['tur'] == 'rastgele' and son(YK, 'D-' + k)]
    q = {}; src = (V2 / 'kod/kaynak.py').read_text('utf8').split("d = np.load(KOK / 'results/misfit.npz')")[0]; exec(src, q)
    R = q['R']; iz = np.random.default_rng(2).integers(0, len(R), 60); eks = [[X(*(R[i, :2] - 45e3 * R[i, 2:])), X(*(R[i, :2] + 25e3 * R[i, 2:]))] for i in iz]
    kay = oku_csv('kizilkaya_kaynak.csv'); yer = q['y'][['x', 'y']]; yerler = [[ad, *X(*yer.loc[ad])] for ad in ('Nevşehir', 'Aksaray', 'Derinkuyu', 'Yeşilhisar', 'Niğde', 'Ürgüp', 'İncesu')]
    vol = [[ad, *X(*cevir(4326, 32636).transform(lo, la))] for ad, lo, la in (('Erciyes', 35.447, 38.531), ('Hasandağ', 34.17, 38.13))]
    sak(dict(en=(B[1] - B[0]) / 1000, boy=(B[3] - B[2]) / 1000, oneri=ON, rastgele=ras, ilk=5, opus=E, **{'not': NOT}, mp1=[X(*p) for p in q['q1']], mp2=[X(*p) for p in q['q2']], eksen=eks, kaynak=[dict(ad=t.kaynak, xy=X(t.x, t.y), sap=t.eksenden_km, alt=t.eksen_alt, ust=t.eksen_ust) for t in kay.itertuples()], yer=yerler, vol=vol), 'harita.json')
    print(pd.DataFrame(ON).drop(columns=['day', 'xy', 'birim']).to_string())

if __name__ == '__main__':
    s = oyun(); ezber(); harita(); gorsel(); print(len(s), 'çift;', sum(f.stat().st_size for f in G.iterdir()) // 10**6, 'MB görüntü;', {f.name: f.stat().st_size // 1000 for f in DV.iterdir()})
