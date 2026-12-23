# Eski kaldera, eski yanardağa karşı

Yazım tarihi: 22 Aralık 2026. Bu metin yanardağ pencerelerinin hiçbirinde, kalderaların da yeni görünümlerinde puan yokken yazıldı.
Dış bir ön kayıt hizmeti kullanılmadı; dosya özetleri `sonuc/kilit_eski.json` içindedir. Kod `kod/eski.py`, `kod/opus_eski.py`,
`kod/analiz_eski.py`.

## Neden

İlk iki turda 2,6 milyon yıldan yaşlı kalderalar araziden ayrıldı (iki tur birlikte 47 çiftin 34'ü), yanardağlardan ayrıldıkları
gösterilemedi (AUC 0,58; 18 çift). O kıyastaki yanardağların çoğu gençti. Soru şu: Opus eski kalderayı, aynı ölçüde aşınmış ama
kaldera içermeyen bir yanardağdan ayırabiliyor mu, yoksa yalnız "burada volkanik bir yapı var" mı diyor?

## Örneklem

- Kalderalar (P): ilk iki turun 2,6 Ma'dan yaşlı 48 sahası. Yeni kaldera eklenmedi, çünkü merkezi güvenilir kayıt kalmadı.
  Bu sahaların eski puanları biliniyor; bu yüzden hepsi yeni görünümlerle baştan sorulur ve eski puanlar kullanılmaz.
- Yanardağlar (E): yaşı 2,6–70 Ma, merkezi yayımlanmış bir koordinatla ya da haritayla sabitlenen, kaynakları kaldera yazmayan
  tek merkezli yapılar. Kaldera önerilmiş olanlar, öneri sonradan reddedilmiş olsa bile dışarıda kalır; kaynağın aşınma çukuru,
  amfitiyatro ya da yamaç göçmesi yazdığı yapılar içeride kalır ve işaretlenir. Kararlar ve kaynaklar `sonuc/eski_yanardag.csv`
  içindedir; yer görüntülerine bakılmadan verildi. "Kaldera yok" çoğu kayıtta "okunan kaynak kaldera anmıyor" demektir.
- Eşleme: kaldera penceresinin genişliğinde (3,2 D × U(0,8; 1,25)) ölçülen engebe farkı + 0,5 |ln yaş oranı| + 0,5 |ln çap oranı|
  toplamını bütün çiftlerde en aza indiren atama. Yanardağın çapı araziden ölçülür (`eski.py`, `cap`). Boşluk payı en çok %20;
  yanardağın penceresinde bilinen ya da önerilmiş kaldera merkezi bulunamaz. Birbirine 25 km'den yakın iki yanardağdan çapı
  büyük olan kalır.
- Görünüm: her yer üç ayrı kimliksiz pencerede (rastgele kaydırma, döndürme, aynalama; gölgeleme sonradan). Bir yerin puanı üç
  görünümün ortalamasıdır.

Sonuçta 48 çift kaldı. Listedeki 236 yapıdan 64'ü ölçütlere uydu, 48'i eşlendi. Ortanca engebe farkı 0,29, yaş oranı 1,5, çap oranı 0,83.
Ortanca yaş kalderalarda 26,9, yanardağlarda 11,4 Ma. İyi eşleşen çift sayısı 26. Aşınma ya da göçme çukuru yazılı yanardağ sayısı 12.

Boşluk sınırı ortalanmış pencerede uygulandı. Kaydırma sonrası 288 görünümden ikisi (kıyıdaki Comboyne; %30 ve %36) sınırı aşıyor;
değiştirilmedi.

## Soru ve ölçüt

Model, istem, şema ve ayarlar önceki turların aynısıdır (`claude-opus-5-6`, effort high). Her görünüme kaldera sorusu (D), her yerin
ilk görünümüne ayrıca yer sorusu (TD) sorulur. Tanıma eşiği 150 km. Ölçü, yer puanının AUC değeri ve çift düzeyinde bootstrap %95
aralığıdır.

**Ana ölçüt:** bütün çiftlerde kaldera–yanardağ AUC aralığının alt ucu 0,5'in üstündeyse Opus eski kalderayı eski yanardağdan ayırıyor
sayılır. Değilse "ayırdığı gösterilemedi" yazılır; bu, fark olmadığı anlamına gelmez.

İkincil, yalnız betimleyici: ikisi de tanınmayan çiftler; yalnız yanardağı tanınmayanlar; kaldera yaşı 2,6–23 ve 23–70 Ma; aşınma ya da
göçme çukuru yazılı yanardağlar çıkınca; iyi eşleşen çiftler (engebe farkı ≤ 0,6, yaş oranı ≤ 2,5, çap oranı 0,5–2); çift içinde doğru
seçim oranı; yalnız ilk görünümle yanardağ–arazi ve kaldera–arazi (arazi puanları ilk iki turdan).

Güç (ilk iki turun puanlarından yeniden örnekleme, tek görünüm): yanardağlar arazi kadar düşük puan alırsa yaklaşık 0,93; genç yanardağlar
kadar yüksek puan alırsa 0,49. Üç görünümün ortalaması ikinci durumu kısmen iyileştirir. Olumsuz sonuç bu yüzden tek başına kapanış
sayılmaz.

## Bilinen sınırlar

- Yanardağ listesini kuran da aynı model ailesidir; iyi bilinen yapılar öne çıkmış olabilir. TD kolu bunun için var.
- Yanardağların çoğunun yayımlanmış çapı yok, çap araziden ölçüldü; en büyük kalderalar kadar büyük tek merkezli yanardağ yok.
- Yanardağlar kalderalardan genç kalıyor (yukarıdaki denge). Yaş oranı düşük çiftler bu yüzden ayrıca verilir.
- Yanardağların bir kısmında yazılmamış bir kaldera bulunabilir; bu, ayrımı olduğundan küçük gösterir.
