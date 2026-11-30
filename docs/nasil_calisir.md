# Lambaura nasıl çalışır? (Ekip için basit rehber)

Bu rehber, jüri "bu nasıl çalışıyor?" ya da "bu fonksiyon ne yapıyor?" diye sorduğunda cevap verebilmen için.
Her bölümde önce **tek cümlelik özet**, sonra **benzetme**, sonra **gerçekte ne oluyor** var.

---

## 1. Büyük resim

**Özet:** Telefon gece boyunca hareketi ölçer, bir yapay zekâ modeli "bu hareket nöbete benziyor mu?" diye sorar, benziyorsa önce sana "iyi misin?" diye sorar, cevap gelmezse yakınlarına haber verir.

```
hareket sensörü -> 10 saniyelik parçalar -> 8 sayı (özellik) -> model -> skor (0-1)
-> skor 2 kez üst üste eşiği geçti mi? -> "İyi misin?" -> cevap yok -> yakınlara uyarı
```

---

## 2. Veri: SeizeIT2

**Özet:** Avrupa'daki 5 hastanede 125 epilepsi hastasının, göğüslerine takılı sensörle kaydedilmiş ~11.600 saatlik verisi. İçinde 883 nöbet var ve her nöbetin başlangıcını ve bitişini doktorlar video-EEG'ye bakarak işaretlemiş.

**Benzetme:** Bir ders kitabı ve cevap anahtarı. Sensör kayıtları "sorular", doktorların işaretlediği nöbet zamanları "cevaplar".

**Önemli:** Sensör **göğüse yapıştırılmış**, telefon değil. Sonuçlarımız göğüse takılan bir sensör için geçerli.

---

## 3. Eğitim ve test: kilitli sınav

**Özet:** İlk gün 125 hastayı ikiye ayırdık: 94 eğitim, 31 test. Model sadece 94 hastayla eğitildi. 31 hastaya sadece en sonda, bir kere baktık.

**Benzetme:** Çalışma soruları ve mühürlü sınav kâğıdı. Öğrenci (model) çalışma sorularıyla çalışır; mühürlü kâğıt bir kere açılır.

**Neden hasta bazında ayırdık?** Aynı hastanın bir gecesi eğitimde, öbür gecesi testte olsaydı, model o kişinin hareketlerini "tanıyıp" kopya çekmiş olurdu. Yeni bir hastada ne kadar iyi çalıştığını bilmek istiyoruz.

**Dosya:** `src/make_split.py` (ayırmayı yapan kod), `configs/split.json` (kim nerede).
**Seed 42:** Rastgele ayırmanın her seferinde aynı çıkması için kullanılan sabit sayı. Başka biri kodu çalıştırınca aynı hastaları aynı gruplarda görür.

---

## 4. Pencereler: kaydı küçük parçalara bölmek

**Özet:** Kayıt 10 saniyelik parçalara bölünür, her 5 saniyede bir yeni parça başlar.

**Benzetme:** Bir filmi 10 saniyelik kliplere ayırıp her klibe ayrı ayrı bakmak.

**Önemli kural:** Telefon geleceği göremez. Bu yüzden her hesap **sadece geçmişe** bakarak yapılıyor. Eğitimde de, telefonda da aynı şekilde.

**Dosya:** `src/stream_features.py`

---

## 5. Özellikler: her parça için 8 sayı

Model ham sinyale değil, her 10 saniye için hesaplanan 8 sayıya bakar:

| Özellik | Basitçe ne demek |
|---|---|
| `rel_band` | 2-8 Hz aralığındaki titreşim ne kadar güçlü? (Kasılmalar bu hızda) |
| `rel_low` | Daha yavaş hareket (dönme, kımıldama) ne kadar güçlü? |
| `rel_std` | Hareket ne kadar dalgalı? |
| `rel_line` | Sinyal ne kadar "zikzak" yapıyor? |
| `rel_band_30s` | Son 30 saniyedeki ortalama titreşim |
| `peak_ratio` | Hareket **ritmik** mi? (Enerji tek bir hızda mı toplanmış?) |
| `dom_freq` | En baskın titreşim hızı kaç Hz? |
| `tilt_change` | Son 2 dakikada vücudun duruşu ne kadar değişti? |

**En önemli fikir: "rel_", yani göreli.** İlk modelimiz neredeyse hiçbir şey yakalayamadı. Sebebi: her hastanın sensörü farklı ölçekte ölçüyordu (birinin "sakin" değeri başkasının "çok hareketli" değerinden büyüktü). Çözüm: her sayıyı **o kişinin son bir saatine göre** ifade etmek.

**Benzetme:** "Bu kişi bağırıyor mu?" sorusuna sesin desibeline bakarak değil, "bu kişinin normal sesine göre ne kadar yüksek?" diye bakmak.

**Fonksiyonlar:**
- `window_base()`: bir 10 saniyelik parçanın temel sayılarını hesaplar.
- `context_features()`: bu sayıları kişinin son bir saatine göre göreli hale getirir.

---

## 6. Model: gradient-boosted trees (karar ağaçları)

**Özet:** 150 tane küçük karar ağacı. Her biri birkaç evet/hayır sorusu sorar, cevapları toplanınca 0 ile 1 arasında bir "nöbet skoru" çıkar.

**Benzetme:** "20 soru" oyunu. Bir ağaç şöyle sorar: "Titreşim, kişinin normalinin 100 katından fazla mı? Evetse: Hareket ritmik mi? Evetse: skoru artır." 150 ağacın her biri biraz farklı sorular sorar ve hepsinin oyu toplanır. Her yeni ağaç, öncekilerin yaptığı hataları düzeltmeye çalışır ("boosting").

**Neden bu model?**
- Basit modeller (eşik, lojistik regresyon) "çok hareket = nöbet" diye düşündü ve yürümeyi nöbetten ayıramadı.
- Ağaçlar "bu aralıkta ve ritmikse" gibi soruları öğrenebiliyor.
- Küçük olduğu için telefonda çalışabiliyor (`app/model.json`, 177 KB).

**Kütüphane:** scikit-learn, `HistGradientBoostingClassifier`.
**Dosya:** `src/phone_model.py`

---

## 7. Eşik ve alarm kuralı

**Eşik:** Skor kaçı geçince alarm verilsin? Eşiği **eğitim hastalarında**, "günde en fazla 2 yanlış alarm" olacak şekilde seçtik (~0,95).

**Benzetme:** Duman dedektörünün hassaslık ayarı. Çok hassas olursa her yemek pişirdiğinde öter; az hassas olursa yangını kaçırır.

**Alarm kuralı:** Skor **2 parça üst üste** eşiği geçerse alarm. Sonra 2 dakika yeni alarm yok (zaten "iyi misin?" soruluyor).
**Neden 2 parça?** Tek bir sarsıntı (telefonu düşürmek) alarm vermesin diye.

**Dosya:** `src/metrics.py`, fonksiyon `alarms_for_run()`

---

## 8. Ölçüm: nasıl değerlendirdik?

| Ölçü | Anlamı | Birimi |
|---|---|---|
| **Duyarlılık (sensitivity)** | Nöbetlerin yüzde kaçını yakaladık? | % |
| **Yanlış alarm** | Nöbet yokken kaç kez alarm verdik? | 24 saatte kaç kez |
| **Gecikme (latency)** | Nöbet başladıktan kaç saniye sonra alarm verdik? | saniye |

**"Yakalandı" ne demek?** Alarm, nöbetin başlangıcından 30 saniye önce ile bitişinden 60 saniye sonra arasında çaldıysa.

**Güven aralığı (%67-100) ne demek?** Sadece 11 tonik-klonik nöbet var. Az sayıda örnekle sonuç şans eseri iyi ya da kötü çıkabilir. Bootstrap yöntemiyle hastaları 2000 kez rastgele yeniden seçip sonucu tekrar hesapladık. Gerçek oranın büyük ihtimalle %67 ile %100 arasında olduğunu söylüyor. **Az veri = geniş aralık.**

**Benzetme:** Bir basketbolcu 11 atıştan 10'unu soktu. Gerçekten %91'lik bir atıcı mı, yoksa şanslı bir gün mü? 11 atış bunu kesin söylemeye yetmez.

---

## 9. Sonuçlar (ezberle)

- Kilitli test, tek sefer: **11 tonik-klonik nöbetin 10'u** yakalandı (%91, güven aralığı %67-100).
- **Günde 2,15 yanlış alarm.**
- Nöbet başladıktan **ortalama ~56 saniye** sonra alarm.
- Basit kural (sadece hareket gücü): 11'de **0**.
- Hareketsiz nöbetleri çoğunlukla yakalamıyoruz; zaten iddia etmiyoruz.

---

## 10. Python ve telefon aynı şeyi mi yapıyor? (Parite testi)

**Özet:** Model Python'da eğitildi ama telefonda JavaScript ile çalışıyor. İkisine aynı sinyali verip her sayının aynı çıktığını kontrol ettik. Fark: 0,0000000000000002 (bilgisayarın ölçebileceği en küçük fark).

**Benzetme:** Bir yemek tarifini Türkçeden İngilizceye çevirip iki aşçıya aynı malzemeyi verdik; iki yemeğin tadı birebir aynı çıktı.

**Bu test 3 gerçek hata yakaladı** (örneğin model dosyasında JSON'un desteklemediği "sonsuz" sayılar vardı).
**Dosyalar:** `tests/test_parity.py`, `tests/test_parity_real.py`, `app/detector.js`

---

## 11. Uygulama nasıl haber veriyor? (ntfy)

**Özet:** ntfy ücretsiz bir bildirim servisi. Hasta ve yakın aynı "aile kodunu" kullanır. Hastanın telefonu bu koda mesaj gönderir, yakının telefonu bu kodu dinler.

**Benzetme:** İki kişinin ortak, gizli adlı bir telsiz kanalı.

**Mesaj türleri:** olası nöbet, acil durum, her şey yolunda, aura, uyku modu açık/kapalı, "geliyorum".

---

## 12. Dürüst olduğumuz şeyler (jüri bunları sever)

1. Test **göğüs sensörüyle**, hastanede yapıldı. Telefon yatakta test edilmedi.
2. 11 nöbet az; güven aralığı geniş.
3. Yanlışlıkla bir test hastasının bir gecesine önceden baktık; bunu README'de açıkça yazdık ve hiçbir ayarı değiştirmedik.
4. Bazı fikirler işe yaramadı: kalp atışı ve kas sinyali eklemek, nöbet türüne göre kişisel eşik. Bunları da yazdık.

---

## 13. Jürinin sorabileceği sorular (İngilizce cevaplarıyla)

**Q: What does your model actually do?**
A: Every 5 seconds it looks at the last 10 seconds of movement, turns it into 8 numbers, and gradient-boosted trees give a seizure score between 0 and 1. If the score is above the threshold twice in a row, the phone asks "Are you OK?".

**Q: Why are the features "relative"?**
A: Sensor scale differs a lot between people. Our first model failed because of this. So we compare every window with the same person's previous hour.

**Q: How did you make sure the test was fair?**
A: We split patients, not windows, on day 1 with a fixed seed. The 31 test patients were never used for training or for choosing the threshold. We committed the test script before running it, and ran it once.

**Q: What does `context_features` do?**
A: It takes the basic numbers of each window and subtracts the median of the same person's previous hour, so the model sees "how unusual is this for this person".

**Q: What does `alarms_for_run` do?**
A: It turns the scores into alarms: an alarm needs two windows in a row above the threshold, and after an alarm there is a 2-minute pause.

**Q: Why is the confidence interval so wide?**
A: There are only 11 tonic-clonic seizures in the test set. With so few, the true rate could be anywhere from about 67 to 100 percent. We need more data.

**Q: Your test used a chest sensor. Does it work on a phone?**
A: The phone runs exactly the same code and model; we tested that they give the same numbers. But a phone on a mattress sees weaker movement, and we have not tested it with real seizures. That is why our next step is a cheap chest band.

**Q: How many false alarms would a user get?**
A: About 2 per 24 hours in hospital data, which includes daytime. At night it is probably fewer, but we have not measured that with patients.

**Q: Who could be harmed?**
A: Someone who trusts the app and it misses a seizure; families who get tired of false alarms; people with seizures without movement, for whom it does not work. We say all of this in the app and in the README.

**Q: What did AI tools do in your project?**
A: (Kendi yazdığın AI beyanına göre cevapla. Örneğin: an AI assistant helped write code and documentation; we chose the question, ran every step, checked the results, and tested the app ourselves.)
