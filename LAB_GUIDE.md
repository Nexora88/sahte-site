# SahteSite — Uygulamalı Güvenlik Laboratuvarı

Bu belge yalnızca kendi bilgisayarında, `127.0.0.1:5000` üzerinde çalışan eğitim uygulaması içindir. Siteyi internete açma, gerçek hesap/parola kullanma ve başkalarının sistemlerinde bu testleri yapma.

## Demo hesapları
| Kullanıcı | Parola | Beklenen rol |
|---|---|---|
| admin | admin123 | admin |
| ayse | 123456 | customer |
| mehmet | password | customer |

## Senaryolar

### 1. SQL Injection — ürün araması
- Sayfa: `/search?q=...`
- Amaç: Arama parametresinin SQL sorgusuna güvenli parametre olarak değil, metin birleştirme ile eklendiğini gözlemle.
- Başarı ölçütü: Normal arama ile değiştirilmiş sorgunun sonuçlarını karşılaştır; SQLite hata mesajlarını ve davranış farklarını not et.
- Düzeltme: `LIKE ?` parametreli sorgu, wildcard kaçış politikası ve hata mesajlarını kullanıcıdan saklama.

### 2. Reflected XSS — arama ifadesi
- Sayfa: `/search?q=...`
- Amaç: Arama teriminin `safe` filtresiyle HTML olarak basıldığını doğrula.
- Zararsız PoC: `<script>alert('lab-xss')</script>`
- Düzeltme: Jinja otomatik escaping'i koru; kullanıcı girdisini `safe` ile işaretleme.

### 3. Stored XSS — ürün yorumları
- Sayfa: `/product/1`
- Amaç: Yorum alanına zararsız bir test işareti girip sayfa yeniden yüklendiğinde nasıl işlendiğini gözlemle.
- Düzeltme: HTML escaping; gerekiyorsa izin listeli HTML sanitizer; CSP ekle.

### 4. IDOR — sipariş görüntüleme
- Sayfalar: `/orders/1`, `/orders/2`
- Amaç: Farklı demo hesaplarıyla giriş yapıp sipariş numarası değiştiğinde başka kullanıcıya ait demo kaydın gösterilip gösterilmediğini incele.
- Düzeltme: Kaydı `WHERE id=? AND user_id=?` ile sorgula; admin erişimini ayrıca ve açıkça tanımla.

### 5. Mass assignment — profil rolü
- Sayfa: `/profile`
- Amaç: Profil formunun rol alanını da istemciden kabul ettiğini fark et. Rol, normal kullanıcı tarafından değiştirilebilir olmamalıdır.
- Düzeltme: İzin verilen alanları sunucu tarafında sabit listeyle belirle; rol değişikliğini ayrı, yetkili yönetim iş akışına taşı.

### 6. Zayıf kimlik doğrulama ve oturum
- İncele: `app.py` içindeki sabit Flask secret ve demo parolalarının düz metin saklanması.
- Düzeltme: Güçlü rastgele secret, ortam değişkeni/secret manager, Argon2id veya bcrypt parola hash'i, oran sınırlama, güvenli cookie ayarları, oturum yenileme ve MFA.

### 7. CSRF ve sipariş bütünlüğü
- İncele: POST formlarında CSRF token bulunmaması ve checkout tutarının istemciden kabul edilmesi.
- Düzeltme: CSRF koruması, sipariş toplamını sunucuda ürün/fiyat/stok verisinden hesaplama, idempotency ve işlem doğrulama.

## Rapor şablonu
Her bulgu için şunları kaydet:
1. Başlık ve önem derecesi
2. Etkilenen rota ve parametre
3. Ön koşullar / demo hesap
4. Tekrarlanabilir adımlar
5. Beklenen ve gözlenen davranış
6. Etki (yalnızca sahte verilerle)
7. Kök neden
8. Kod düzeltmesi
9. Düzeltme sonrası tekrar test sonucu

## Temizleme
Uygulamayı durdur ve `instance/shop.db` dosyasını sil. Sonraki başlatmada demo veri tabanı yeniden oluşturulur.
