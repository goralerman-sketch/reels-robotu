# Reels Robotu

Her gün 12:30 ve 21:00'de (Türkiye saati) sıradaki metni müzikli bir Reels videosuna çevirir ve Instagram sayfasında yayınlar. Yalnızca kendi sayfanda paylaşım yapar; başka hesapları beğenmez, yorum yazmaz.

## Kurulum
1. Instagram sayfanı aç, ayarlardan **profesyonel hesaba** (içerik üretici) geçir.
2. Bu dosyaları GitHub'da **herkese açık** bir depoya yükle. Instagram videoyu bu depodan çeker, gizli depoda çalışmaz.
3. developers.facebook.com adresinde Business türünde bir uygulama oluştur. **Instagram > API setup with Instagram login** bölümünde sayfanı ekle, **Generate token** ile anahtarı al. İzinler: `instagram_business_basic`, `instagram_business_content_publish`.
4. Depoda **Settings > Secrets and variables > Actions > New repository secret**: ad `IG_TOKEN`, değer anahtar. Anahtarı başka hiçbir yere yazma.
5. **Actions > Reels paylaş > Run workflow > deneme** ile yayınlamadan sına. Sonra **hemen paylas** ile ilk gönderiyi at.

## Sonrası
- **Durdurmak:** Actions > Reels paylaş > ••• > Disable workflow.
- **Sayfa adını videoya yazmak:** `ayarlar.json` içinde `"sayfa_adi": "@adin"`.
- **Saat değiştirmek:** `ayarlar.json` ve `.github/workflows/paylas.yml` birlikte değişir. İş, paylaşım saatinden yaklaşık 45 dakika önce başlamalı (dosyadaki saatler UTC, Türkiye'den 3 saat geri).
- **Yeni metin:** `icerik/metinler.json` dosyasına yeni `no` ile ekle. Metin bitince robot aynı gönderiyi tekrarlamaz, durur ve GitHub e-posta gönderir.
- Erişim anahtarı 60 gün geçerlidir; robot haftada bir kendisi yeniler.
