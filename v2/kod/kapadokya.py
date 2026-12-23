"""Yayımlanmış Kapadokya önerilerini S ve S2 ile sınar. Boş dağılım: bölge içinde aynı çaplı rastgele sanal hedefler."""
import pandas as pd
from ortak import *
import sayisal, sayisal2
from sayisal import YARICAP

B = (547950, 718050, 4195800, 4309200)          # ilk çalışmanın bölgesi, UTM 36N
# Güzelyurt: Narlıgöl kuzey sınırda, Bozköy güney duvarının hemen dışında, Kayırlı doğuda (özetteki tarif); ±2 km.
# Misli Ovası: Konaklı (eski adı Misli) ile Gölcük arasındaki düzlük; ±5 km.
ONERI = [('Nevşehir–Acıgöl', 'Kavak, Zelve', 645903, 4266706, 15000, 'Froger ve ark. 1998; Le Pennec ve ark. 2005 Şekil 1'),
         ('Derinkuyu', 'Sarımaden, Cemilköy, Gördeles, Kızılkaya', 637724, 4241016, 28000, 'Froger ve ark. 1998; Le Pennec 2000'),
         ('Çiftlik', 'Kavak, Cemilköy, Kızılkaya', 628990, 4228160, 12000, 'Pasquarè ve ark. 1988; Hacıoğlu ve ark. 2023'),
         ('Güzelyurt', 'Gördeles', 626500, 4239300, 9000, 'Atıcı ve ark. 2024 (EGU24-632)'),
         ('Misli', 'Kızılkaya', 659000, 4227000, 15000, 'Schumacher ve Mues-Schumacher 1996; çap verilmedi, 15 km varsayıldı'),
         ('Genç Acıgöl', 'Acıgöl tüfleri', 641247, 4267130, 10500, 'Sunyé-Puchol ve ark. 2026'),
         ('Keçikalesi', '-', 597690, 4213560, 5000, 'Uslular ve ark. 2021; 5 km alt sınırına yükseltildi')]

if __name__ == '__main__':
    M = 4256; sayisal.N = sayisal2.N = M; sayisal.W = sayisal2.W = M * 40
    f = VERI / 'kapadokya_40m.npy'; cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2
    if not f.exists(): np.save(f, oku(32636, cx, cy, M * 40, M, 0))
    z = np.load(f); z = np.where(su(z), np.nan, z).astype('float32'); g = VERI / 'kapadokya_puan.npz'
    if not g.exists():
        P, c = sayisal.tara(z); np.savez_compressed(g, S=P, S2=sayisal2.tara2(z)[0], c=c)
    q = np.load(g); c = q['c']; X, Y = np.meshgrid(cx + (c - M / 2) * 40, cy - (c - M / 2) * 40); rng = np.random.default_rng(3)
    k = pd.read_csv(SONUC / 'sayisal_puan.csv'); k = k[(k.kol == 'S2') & (k.tol == '9km') & k.grup.isin(['G3', 'G4'])]
    ek = [(m['code'], 'Codex A', m['x'], m['y'], max(5000, m['D']), 'ilk tarama') for m in al(V2.parent / 'results/candidates.json')
          if m['code'] in ('M001', 'M002')]
    out = []
    for ad, birim, x, y, D, kay in ONERI + ek:
        r = (2 * YARICAP / D >= .5) & (2 * YARICAP / D <= 2); s = dict(oneri=ad, birim=birim, x=x, y=y, D_km=D / 1000, dayanak=kay)
        for kol in ('S', 'S2'):
            H = np.nan_to_num(q[kol][r], nan=-1).max(0); t = max(.4 * D, 5000)     # yeri tarif edilmiş önerilerde 5 km taban
            en = lambda a, b: H[np.hypot(X - a, Y - b) <= t].max()
            bos = np.array([en(*v) for v in np.c_[rng.uniform(B[0] + 8e3, B[1] - 8e3, 1500), rng.uniform(B[2] + 8e3, B[3] - 8e3, 1500)]])
            h = en(x, y); s[kol] = round(float(h), 3); s[kol + '_bolgede_p'] = round(float((np.sum(bos >= h) + 1) / 1501), 3)
        # Kıyasta bu puana ya da üstüne çıkma sıklığı: eski kaldera ve kontrol
        s['eski_kaldera>='] = round(float((k[k.tur == 'P'].hedef >= s['S2']).mean()), 2)
        s['kontrol>='] = round(float((k[k.tur == 'C'].hedef >= s['S2']).mean()), 2); out.append(s)
    d = pd.DataFrame(out); d.to_csv(SONUC / 'kapadokya_oneriler.csv', index=False, encoding='utf-8-sig')
    print(d.drop(columns=['dayanak', 'x', 'y']).to_string(index=False))
