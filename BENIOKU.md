# Reels Robotu

Her gün 12:30 ve 21:00'de (Türkiye saati) sıradaki metni müzikli bir Reels videosuna çevirir ve Instagram sayfasında yayınlar. Yalnızca kendi sayfanda paylaşım yapar; başka hesapları beğenmez, yorum yazmaz.

## Kurulum
1. Instagram sayfanı aç, ayarlardan **profesyonel hesaba** (içerik üretici) geçir.
2. Bu dosyaları GitHub'da **herkese açık** bir depoya yükle. Instagram videoyu bu depodan çeker, gizli depoda çalışmaz.
3. developers.facebook.com/apps > **Create app**. Kullanım: **Manage messaging & content on Instagram**. Bir işletme portföyü (business portfolio) seç ya da oluştur. Uygulama **Development** modunda kalsın.
   Sonra **Use cases > Customize > API setup with Unified login**: yapılandırmayı oluştur, **Generate access tokens > Add account** ile sayfanı ekle, daveti instagram.com'da kabul et (**Settings > Website permissions > Apps and websites > Tester invites**), **Generate token** ile anahtarı al. İzinler: `instagram_basic`, `instagram_content_publish`.
4. Depoda **Settings > Secrets and variables > Actions > New repository secret**: ad `IG_TOKEN`, değer anahtar. Anahtarı başka hiçbir yere yazma.
5. **Actions > Reels paylaş > Run workflow > baglanti kontrol** ile anahtarı sına. Sonra **hemen paylas** ile ilk gönderiyi at.

## Sonrası
- **Durdurmak:** Actions > Reels paylaş > ••• > Disable workflow.
- **Sayfa adını videoya yazmak:** `ayarlar.json` içinde `"sayfa_adi": "@adin"`.
- **Saat değiştirmek:** `ayarlar.json` ve `.github/workflows/paylas.yml` birlikte değişir. İş, paylaşım saatinden yaklaşık 45 dakika önce başlamalı (dosyadaki saatler UTC, Türkiye'den 3 saat geri).
- **Yeni metin:** `icerik/metinler.json` dosyasına yeni `no` ile ekle. Metin bitince robot aynı gönderiyi tekrarlamaz, durur ve GitHub e-posta gönderir.
- `EAA` ile başlayan anahtarın süresi dolmaz. Eski tür, 60 günlük anahtarı robot haftada bir kendisi yeniler.
