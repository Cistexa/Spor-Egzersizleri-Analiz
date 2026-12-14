# Spor Egzersizleri Analiz

Sayısal Görüntü İşleme dersi için geliştirdiğim bu Windows uygulaması, kamera görüntüsünden eklem açılarını ölçerek egzersiz tekrarlarını sayar. Her tekrarın sonunda formu değerlendirir. Kayıtlı videolarda hareketin adını da tahmin eder.

## Kurulum

Windows üzerinde 64 bit Python 3.12 ile test edildi. Projeyi indirdikten sonra proje klasöründe PowerShell açıp şu komutları çalıştırın.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Model dosyaları projeye dahildir. Kurulumdan sonra **Egzersiz Takibi.cmd** dosyasına çift tıklayın.

## Kullanım

**Canlı kamera** için arayüzden egzersizi seçin. Kamerayı sabit tutun ve hareket boyunca ilgili eklemlerin görünmesini sağlayın. Sol alttaki 3D manken örnek hareketi gösterir. Tekrarı tamamladığınızda ekranda sayaç ve form sonucu görünür.

| Egzersiz | Kamera konumu | İzlenen özellikler |
| --- | --- | --- |
| Şınav | Yandan | Dirsek açısı ve kalça hizası |
| Mekik | Yandan | Kalça ve diz açıları |
| Dambıl curl | Yandan | Dirsek açısı ve üst kolun gövdeden uzaklaşması |
| Lateral raise | Önden | Kolun yana açılması ve dirsek bükülmesi |
| Shoulder press | Önden | Dirseğin açılması ve gövde eğimi |

**Video analizi** için “Video seç ve hareketi tahmin et” düğmesine basın. Tek kişinin aynı egzersizi birkaç kez yaptığı bir kayıt seçin. Uygulama önce hareketi tahmin eder, ardından videoyu baştan işleyerek doğru ve hatalı tekrarları sayar. Hareket yeterince belirgin değilse tahmin vermez.

Kamera veya video penceresini kapatmak için **Q** ya da **Esc** tuşuna basın.

## Görüntü işleme ve modeller

- [kamera.py](kamera.py) OpenCV ile kareleri okur. Önceden eğitilmiş MediaPipe Pose modeli eklem noktalarını çıkarır. Tekrar sayacı son üç açının ortancasını izler ve başlangıç konumuna dönüşü kontrol eder.
- [tanima.py](tanima.py) gövde eğimi, dirsek açısı, omuz açısı ve bilek yüksekliğinin 10. ve 90. yüzdeliklerini hesaplar. Bu sekiz değeri beş egzersizin öğrenilmiş sınıf merkezleriyle karşılaştırır.
- [model.py](model.py) her egzersiz için ayrı bir lojistik regresyon modeli eğitir. Model, hareket aralığı ve hizalama ölçümlerinin belirlenen sınırları ne kadar aştığına göre form puanı verir.
- [rehber.py](rehber.py) seçilen hareketi gösteren 3D mankeni çizer.

## Eğitim ve test

Hareket tanıma için 1.750 sentetik hareket döngüsü, form değerlendirmesi için 12.500 sentetik tekrar kullandım. Form modelleri, ayrı üretilen 5.000 sentetik örneğin 4.912’sinde etiketleme kurallarıyla aynı kararı verdi (%98,24). Gerçek kullanıcı videolarında hareket tanıma ve form değerlendirme doğruluğu henüz ölçülmedi.

Modelleri yeniden eğitmek için aşağıdaki komutu çalıştırabilirsiniz. Bu işlem `model.json` ve `hareketler.json` dosyalarını günceller.

```powershell
.\.venv\Scripts\python.exe model.py
```
