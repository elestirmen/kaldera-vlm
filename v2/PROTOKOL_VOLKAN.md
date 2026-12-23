# Kapadokya volkan taraması

Yazım tarihi: 22 Aralık 2026. Bu metin tarama alanındaki hiçbir pencerede yanıt yokken yazıldı. Dış bir ön kayıt hizmeti kullanılmadı;
dosya özetleri `sonuc/kilit_volkan.json` içindedir. Kod: `kod/volkan_kayit.py`, `kod/volkan.py`, `kod/opus_volkan.py`,
`kod/analiz_volkan.py`. Dünya genelindeki uyum deneyi kullanıcı kararıyla bırakıldı.

## Soru

Opus 5.6, Kapadokya'nın tamamını yalnız arazi görüntüsünden tararsa yayımlanmış volkanların ne kadarını bulur, işaretlerinin ne kadarı
kayıtlarda vardır?

## Gerçek veri

Uslular ve ark. (2021, JVGR 416, 107280) Orta Anadolu'da 540 Kuvaterner bacası inceledi. Koordinat listesi makalenin dergi ekindedir ve
elimizde yok; konumlar CC BY 4.0 lisanslı ön baskının Şekil 1B'sinden sayısallaştırıldı. 451 baca okundu (245 koni, 184 dom, 22 maar ve
tüf halkası). Tablo 1'deki türü belli bacaların sayısı 428'dir; tablodaki 112 "ayrılmamış" bacadan kaçının şekilde olduğu bilinmiyor.
Şeklin arazi gölgesi GEM-15 ile eşleştirilip yaklaşık 180 m'lik kayma düzeltildi; kalan fark ortanca 10 m, %90'ı 26 m'nin altında. Renk
anahtarı Şekil 2'ninkidir, çünkü Şekil 1'in lejantı metinle ve Tablo 1 ile çelişiyor. Tarama alanında 337 baca ve aynı şekilden 13 büyük
volkan var.

Liste yalnız Kuvaterner bacalarını kapsar. Daha yaşlı koni ve domlar kayıtta olmadığından, kayıtsız bir işaret yanlış demek değildir.

## Tarama

- Alan: 170 × 113 km (UTM 36N 547950–718050 D, 4195800–4309200 K), GEM-15, 15 m.
- Küçük yapılar: 14 km'lik pencereler, %25 örtüşme, iki geçiş; her geçişte 176 pencere. Merkezler 1,4 km'ye kadar rastgele kaydırılır,
  her pencereye rastgele çeyrek dönüş ve aynalama uygulanır, gölgeleme sonra hesaplanır.
- Büyük yapılar: 60 km'lik pencereler, iki geçişte 24 pencere; yalnız en az 4 km'lik volkan, kaldera ve dom kümesi sorulur.
- Yer sorusu: rastgele 24 küçük pencerede modele neresi olduğu sorulur.
- Model `claude-opus-5-6`, effort high. Yer adı, koordinat, bölge ve kayıt sayısı verilmez.

## Alan dışındaki deneme

Pencere boyutu ve puan eşiği, tarama alanının güneyinde ve doğusunda kalan 10 pencerede (Karapınar, güney Eğrikuyu, doğu Erciyes) seçildi.
14 km ile 24 km benzer çıktı (35 puan eşiğinde F1 0,73 ve 0,74); küçük yapıları daha iri gösteren 14 km alındı. Eşik 35 seçildi.

## Ölçüler

Bir yerin puanı iki geçişin ortalamasıdır; işaretlenmediği geçişten 0 alır. İşaret ile kayıt en çok 500 m uzaklıkta bire bir eşlenir.

**Ana ölçü:** puanı en az 35 olan işaretlerde bulunan oran (eşleşen / kayıt), kayıtlı oran (eşleşen / işaret) ve F1; 10 km'lik bloklarla
bootstrap %95 aralığı. F1 aralığının alt ucu, işaretler rastgele yönde 2–4 km kaydırıldığında çıkan değerlerin %97,5'inden büyükse uyum
rastlantıdan fazla sayılır. Aynı sayıda işaret veren sayısal koni süzgeciyle F1 farkı aralığıyla birlikte verilir.

İkincil, yalnız betimleyici: 300, 750 ve 1000 m uzaklık sınırı; 20, 50, 65 ve 80 puan eşiği; iki geçişin birbirini tekrarlaması; volkan alanı ve
türe göre bulunan oran; eşleşenlerde tür uyumu (kappa); büyük yapılar (5 km sınırıyla); yer sorusu.

Kayıtta olmayan işaretler ayrı listelenir ve "yeni volkan" diye adlandırılmaz; harita ya da saha denetimi isteyen işaretlerdir.

## Bilinen sınırlar

- Kayıt şekilden okundu; üst üste binen daireler yüzünden birkaç baca eksik ya da fazla olabilir. Dergi ekindeki tablo bulunursa denetlenir.
- Model bölgeyi tanıyabilir; döndürme ve aynalama bunu yalnız zorlaştırır.
- Sayısal süzgecin ayarları tarama alanındaki kayda bakılarak denendi; bu, kıyası süzgecin lehine bozar.

## Maliyet

Deneme 10 çağrıda 0,26 USD tuttu. Tarama 400 çağrıdır; tahmin yaklaşık 11,6 USD, harcama sınırı 15 USD.
