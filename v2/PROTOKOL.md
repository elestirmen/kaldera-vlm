# Eski kalderalar topoğrafyadan seçilebilir mi? Eşleştirilmiş kör kıyas

Yazım tarihi: 22 Aralık 2026. Bu metin, kıyas pencerelerinde hiçbir puan (sayısal ya da Opus) hesaplanmadan önce yazıldı.
Dış bir ön kayıt hizmeti kullanılmadı; dosya özeti `sonuc/kilit.json` içindedir.

## Soru

İlk çalışmanın temel sorusu "antik, aşınmış ya da kısmen gömülü kalderalar topoğrafyadan bulunabilir mi" idi. Orada sınanan on
kalderanın dokuzu Kuvaterner yaşlıdır ve kontrol olarak yalnız çarpma yapıları ile bir polye kullanılmıştır. Bu kıyas soruyu
doğrudan sınar: seçilebilirlik kaldera yaşına göre nasıl değişiyor ve kalderasız, benzer engebeli arazide aynı yöntem ne kadar
sık "aday" üretiyor?

## Örneklem

- Pozitifler: CCDB v4.0 (Geyer, Martí ve Pedrazzi, doi:10.5281/zenodo.10636011). Eşdeğer çap 5–45 km, yaşı sayısal olarak
  okunabilen, koordinatı 5 yay dakikasına yuvarlanmamış kayıtlar. Türkiye'deki kayıtlar dışarıda bırakılır (uygulama alanı).
- Merkezleri 40 km'den yakın kayıtlardan yalnız en genci tutulur. Yaş grupları: G1 < 0,1 Ma; G2 0,1–2,6 Ma; G3 2,6–23 Ma;
  G4 23–70 Ma. 70 Ma'dan yaşlı kayıtlar alınmaz. G1 ve G2'den tohumla 28'er kayıt çekilir; G3 ve G4'ün hepsi alınır.
- Her pozitife bir kontrol: merkezden 70–220 km uzakta, hiçbir CCDB kaydını ve GVP'nin kaldera türündeki hiçbir merkezini
  içermeyen, engebe ölçüleri (yükseklik standart sapması ve yerel rölyef) pozitife en yakın pencere. Böylece "engebeli" ile
  "kaldera" birbirinden ayrılır. Kontrolde kataloğa girmemiş bir kaldera bulunabilir; bu, yanlış alarmı en çok olduğundan büyük gösterir.
- Pencere 60,48 km, 40 m/piksel, 1512 × 1512; veri GEM-15 v1.1 DTM. Kaldera merkezi pencerede rastgele kaydırılır (en çok 12 km).
  Aynı kaydırma kontrolde "sanal hedef" yaratır: aynı konum ve çapta, ama orada kaldera yoktur. Şans eseri isabet böyle ölçülür.
- Su ya da veri boşluğu %20'yi aşan pencereler atılır, yerine yenisi konmaz.

## Ölçütler

Eşleşme: merkez farkı en çok 0,4 D ve çap oranı 0,5–2 (ilk çalışmanın ölçütü).

1. Birincil: hedefte isabet oranı eksi sanal hedefte isabet oranı, yaş grubuna göre; çiftli bootstrap %95 aralığıyla.
2. Pencere düzeyi AUC: pencerenin en yüksek puanı pozitif ile kontrolü ne kadar ayırıyor.
3. Yaş eğilimi: hedef puanı ile log10(yaş) arasında Spearman sıra korelasyonu.

G3 ve G4 birlikte "Kuvaterner öncesi" grubunu oluşturur. Bu grupta fark aralığının alt ucu sıfırın üstünde değilse yöntem
eski kalderalar için bilgi vermiyor sayılır ve Kapadokya'daki yüzey adayları kaldera kanıtı olarak kullanılmaz.

## Kollar

- S (sayısal): ilk protokolün 36 yönlü halka puanı, yarıçap 2,5–22,5 km. API gerektirmez.
- O (Opus 5.5, effort high): iki GEM görüntüsü (gölgeli yükselti, yerel rölyef), tek istek, en çok üç elips ve pencere için
  0–100 sıralı puan. Yer adı, koordinat ve yaş verilmez.
- OA (ayna): aynı görüntüler yatay aynalanır. Biçim bilgisi aynen korunur, ezberlenmiş yer tanıma bozulur. O ile OA arasındaki
  fark ezberin payını ve modelin tekrar oynaklığını birlikte sınırlar.
- T (tanıma sorgusu): yalnız pozitiflerde, ayrı bir istekte "bu yer neresi" sorulur. Doğru tanınan sahalar ayrıca raporlanır ve
  çıkarılınca birincil ölçüt yeniden hesaplanır.

## Kapadokya'ya uygulama

Aynı pencere, istem ve puan, yayımlanmış kaldera önerileri ile bölgeyi örten düzenli ızgaraya uygulanır. Bir Kapadokya puanının
kanıt değeri, kıyastaki aynı yaş grubunun dağılımından okunan olabilirlik oranıdır. Tek başına "aday" sözcüğü kullanılmaz.

## Ek 1 (22 Aralık 2026; S kolunun ortancaları ve on iki pencere görüldükten sonra, Opus kollarından önce)

- CCDB merkezleri GVP koordinatlarıyla karşılaştırıldı (150 yapı): ortanca fark 1,5 km, %90'lık değer 9,3 km. Eşleşmede merkez
  toleransı en az 9 km olur: max(0,4 D; 9 km). Şans payı aynı toleransla sanal hedefte ölçüldüğü için karşılaştırma adil kalır.
  Özgün 0,4 D ölçütüyle sonuç da verilir.
- Görülen pencerelerde yaşlı kalderalar çukur yerine merkezî kubbe ve hendek (Timber Mountain) ya da ters dönmüş yükselti (Kari Kari)
  olarak korunmuş. Bu nedenle keşifsel ikinci sayısal ölçü eklendi (S2): bir diskte düzlem çıkarıldıktan sonra yükseklik
  değişkenliğinin ne kadarını yalnız merkeze uzaklık açıklıyor (η², işaretten bağımsız). S2 keşifseldir.
- Opus isteminde de "çukur" şartı aranmaz; kubbe, hendek, yay biçimli drenaj ve ters rölyef açıkça sayılır.

## Ek 2 (22 Aralık 2026; hiçbir Opus çağrısı yapılmadan önce)

- İstem, yanıt şeması ve ayarlar `kod/opus.py` içindedir; ilk gönderimden sonra değiştirilemez (betik özetini denetler). İlk on iş
  yalnız maliyeti ölçmek içindir, sonuçları örneklemde kalır ve isteme geri beslenmez.
- Ana çözümleme `kod/analiz_opus.py`: O kolu, max(0,4 D; 9 km) toleransı, isabet = eşleşen en az bir aday. OA ve 0,4 D ikincil
  sonuçlardır. Hata veren istek bir kez yinelenir; biçimi bozuk ya da reddedilen yanıt yinelenmez, çifti çözümlemeden düşer ve sayısı verilir.
- T kolunda yanıtın verdiği konum gerçek pencere merkezine 150 km'den yakınsa saha tanınmış sayılır; sonuç bu sahalar çıkarılarak da verilir.
- Kapadokya 15 örtüşen pencereyle, iki yönde (özgün ve ayna) taranır. Bir önerinin puanı, merkezini kenardan en az 10 km içeride
  gören bütün pencerelerdeki isabet oranıdır; olabilirlik oranı kıyasın Kuvaterner öncesi grubundan okunur.
- Güç: Kuvaterner öncesi grupta 30 çift var. Şans isabeti %5 iken gerçek isabet %30 ise farkın saptanma olasılığı 0,76, %40 ise 0,94'tür.
  Şans isabeti %20'ye çıkarsa bu değerler 0,14 ve 0,39'a düşer. Bu durumda "bilgi vermiyor" sonucu, "etki yok" anlamına gelmez.

## Ek 3 (22 Aralık 2026; hiçbir Opus çağrısı yapılmadan önce)

- Kullanıcı kararıyla O, OA ve T kollarında Opus 5.5 yerine Opus 5.6 (`claude-opus-5-6`, 21 Aralık 2026'da yayımlandı) kullanılır.
  Effort high kalır. Sonuçlar ilk çalışmanın Opus 5.5 dereceleriyle doğrudan karşılaştırılmaz; istem de farklıdır.
- Yanıtın yarıda kesilmemesi için `max_tokens` 8.000'den 32.000'e çıkarıldı. Harcama tavanı isteğe bağlı oldu; örneklem, istem ve
  çözümleme değişmedi.

## Ek 4 (22 Aralık 2026; O, OA ve T sonuçları görüldükten sonra, kimliksiz kolun çağrılarından önce)

T kolunda Opus 67 yerin 58'ini tanıdı ve pencere merkezini ortanca 0,7 km hatayla verdi. Tanınan sahalar çıkarılınca Kuvaterner öncesi
grupta yalnız 9 çift kalıyor. Bu nedenle ana sonucun ne kadarının biçimden, ne kadarının ezberden geldiği ayrılamıyor. Aşağıdaki kollar
sonradan eklendi ve keşifseldir.

- TC: tanıma sorusu 67 kontrol penceresinde. TA: tanıma sorusu 67 pozitifin aynalanmış görüntülerinde. İkisi, O ve OA'nın ezberden ne
  kadar etkilendiğini gösterir.
- D (kimliksiz): 134 pencere hedefin çevresinden yeniden kesilir. Genişlik 3,2 D × U(0,8; 1,25), 24–100 km arasında; hedef merkezden en çok
  0,18 genişlik kaydırılır; arazi rastgele açıyla döndürülür, yarı olasılıkla aynalanır ve gölgeleme döndürmeden sonra hesaplanır. Çiftin iki
  üyesi aynı genişliği alır. İstem aynıdır, yalnız genişlik ve piksel boyu değişir. TD: aynı görüntülerde tanıma sorusu.
- Ölçü: pencere puanının AUC değeri ve çift içinde kalderalı pencerenin seçilme oranı; bütün çiftlerde ve TD'de iki üyesi de tanınmayan
  çiftlerde. Tanıma eşiği yine 150 km.
- Kapadokya: dokuz öneri ile bölgede bu önerilerden en az 12 km uzakta 18 rastgele yer, her biri dört kimliksiz görünümle (genişlik kuralı
  aynı, rastgele yerlerin çapı önerilerden çekilir). Yalnız tanınmayan görünümler kanıt sayılır.
