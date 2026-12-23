# Yineleme: aynı soru, kullanılmamış kalderalar

Yazım tarihi: 22 Aralık 2026. Bu metin yeni pencerelerin hiçbirinde puan hesaplanmadan önce yazıldı. Dış bir ön kayıt hizmeti
kullanılmadı; dosya özetleri `sonuc/kilit_yineleme.json` içindedir. Kod `kod/yineleme.py`, `kod/opus_yineleme.py`, `kod/analiz_yineleme.py`.

## Neden

İlk turda kimliksiz kol sonradan eklendi ve keşifseldi. Kuvaterner kalderalarında AUC 0,96, Kuvaterner öncesinde 0,70–0,72 çıktı; yaşlı
grupta 30 çift vardı. İki açık kaldı: sonuç yeni kalderalarda tutuyor mu ve Opus kalderayı sıradan bir yanardağdan ayırabiliyor mu?

## Örneklem

- Genç grup (2,6 Ma'dan genç): CCDB v4.0'da ilk protokolün ölçütlerini geçen (çap 5–45 km, yaşı okunabilen, koordinatı 5 yay
  dakikasına yuvarlanmamış, Türkiye dışı) ve ilk turda seçilmiş 89 kalderadan en az 30 km uzaktaki kayıtlar. Sıra tohumla karılır,
  üç penceresi de bulunan ilk 30 saha alınır. Eşleştirme sonunda yalnız 21 saha kaldı: 55 adayın 34'ü ada ya da kıyı olduğu için
  %20'lik su sınırını ya da kontrol bulma koşulunu geçemedi. Sınır gevşetilmedi.
- Yaşlı grup (2,6–70 Ma): katalogda kullanılmamış kayıtların çoğunun koordinatı 5–30 dakikaya yuvarlanmış. Bu nedenle kataloga ek
  olarak yayınlarda ayrı ayrı haritalanmış kalderalar da alınır. Bir saha ancak merkezi yayımlanmış bir koordinat, harita sınırı ya da
  merkezde olduğu yazılan bir yer adıyla sabitleniyorsa girer. Merkezi saptanamayan, kaldera olduğu tartışmalı, 5 km'den küçük ya da
  kullanılmış bir kalderaya 30 km'den yakın olanlar dışarıda kalır. Kararlar ve kaynaklar `sonuc/yineleme_yasli.csv` içindedir;
  görüntülere bakılmadan verildi. Geriye 18 saha kaldı: 12'si CCDB'den, 6'sı ek listeden. Merkezlerin çoğu ansiklopedi
  maddelerinden; Bursum, Withington, Socorro, Emory ve Crooked River 0,1 dereceye yuvarlı, yani birkaç km kayık olabilir.
- Her sahaya iki karşılaştırma penceresi: C, 70–220 km uzakta, bilinen kaldera içermeyen, engebesi en yakın arazi (ilk turdaki kural;
  eşleştirme bu kez 60 km'lik pencerede değil, hedefin çevresindeki asıl pencerede yapılır). V, dünyadaki 60 rastgele GVP yanardağından
  engebesi en yakın olan; stratovolkan, kalkan, karmaşık yanardağ ya da lav kubbesi, GVP metninde "caldera" geçmeyen ve CCDB'de
  kalderası olmayan. Aynı yanardağ iki kez kullanılmaz.
- Üç pencere de ilk turun kimliksiz işleminden geçer: genişlik 3,2 D × U(0,8; 1,25) (24–100 km), rastgele kaydırma, döndürme, yarı
  olasılıkla aynalama, gölgelemenin sonra hesaplanması.

## Sorular ve ölçüt

Model, istem, şema ve ayarlar ilk turun aynısıdır (`claude-opus-5-6`, effort high). Her pencereye iki ayrı çağrı: D (kaldera sorusu) ve
TD (yer sorusu). Tanıma eşiği 150 km. Ölçü, pencere puanının AUC değeri ve saha düzeyinde bootstrap %95 aralığıdır.

1. Genç grupta kaldera ile arazi kontrolü (P–C). Aralığın alt ucu 0,5'in üstündeyse ilk sonuç yinelenmiş sayılır.
2. Yaşlı grupta P–C, yalnız yeni sahalarla. Alt uç 0,5'in üstündeyse ilk sonuç yinelenmiş sayılır. Değilse sonuç "yinelenemedi" diye
   yazılır; bu, etki olmadığı anlamına gelmez.
3. Genç grupta kaldera ile yanardağ (P–V). Alt uç 0,5'in üstünde değilse puan "kaldera" değil "yanardağ" ölçüyor sayılır.

İkincil: yaşlı grupta P–V; tanınmayan sahalarda aynı kıyaslar; CCDB ve ek liste ayrı ayrı; ilk ve yeni örneklemin birleşimi; çift içinde
doğru seçim oranı; çizilen yapının hedefle örtüşmesi (merkez farkı en çok 0,4 D, çap oranı 0,5–2).

Güç (ilk turun yaşlı puanlarından yeniden örnekleme): ikinci ölçütün sağlanma olasılığı 18 sahada 0,58; ilk turla birleşik 48 sahada
0,96. Yani etki ilk turdaki kadar olsa bile yaşlı grup tek başına beşte iki olasılıkla yetersiz kalır. 18 bağımsız saha daha bulunamadı.

Bilinen sınırlar: ek listeyi kuran da aynı model ailesidir, iyi bilinen kalderalar öne çıkmış olabilir; TD kolu bunun için var. Yaşlı
kalderalar genç yanardağlarla karşılaştırılıyor, yani yaşlı P–V kıyası biçim tazeliğini de ölçer. Kontrol arazisinde ya da yanardağda
kataloğa girmemiş kaldera bulunabilir; bu, ayrımı olduğundan küçük gösterir.
