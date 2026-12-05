NADİRKİTAP AKADEMİK TARAMA — v1.0 pilot

Windows: Python 3.11 veya 3.12 kurun (python.org, Add Python to PATH).
ZIP dosyasını bir klasöre tamamen çıkarın. BASLAT.bat dosyasına çift tıklayın.
İlk çalıştırmada bağımlılıklar internetten kurulur. Tarayıcı açılmazsa
http://127.0.0.1:8501 adresini açın. Kapatmak için terminalde Ctrl+C.
Alternatif: python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1

Kullanım: Güncel kampanyaları getir > satıcıları seç > kitap taramasını başlat
> Excel raporunu indir. Varsayılan 5 satıcı, 3 liste sayfası, 2024–2026,
%20 indirim, 500 TL koşullu net fiyat, ücretsiz kargo öncelikli.
Anahtar kelimeler | ile ayrılır. Tüm satıcılar seçilebilir; küçük pilot önerilir.

Sınırlamalar:
- Canlı HTML bu geliştirme ortamında indirilemedi. Ayrıştırıcılar kamuya açık
  sayfa metinleri ve temsili HTML ile geliştirildi; gerçek ortamda test gerekir.
- robots.txt kontrol edilir. Site engellerse uygulama durur; engel aşılmaz.
- Başlık eşleşmeleri kullanılır. Akademik nitelik, eserin ilk yayın yılı ve
  içerik uygunluğu kullanıcı tarafından ayrıca doğrulanmalı. Basım yılı esas.
- Dil, yıl, fiyat veya satıcı doğrulanamazsa ilan elenir. Kapsam raporu incelenmeli.
- Liste sayfası sınırı nedeniyle tarama kısmi olabilir. Sayfalama yapısı değişebilir.
- İndirim sepet eşiğine bağlıdır. Kargo için net toplam eşiği ihtiyatlı varsayımdır;
  kampanyaların beraber uygulanması ve güncel stok satın alma ekranında doğrulanmalı.
- Sepetler sezgisel önerilerdir, matematiksel optimum değildir. Eksik eşikli sepet
  satın alma önerisi sayılmaz. Ücretli kargo bedeli hesaplanmaz.
- Otomatik satın alma, kullanıcı adı veya parola toplama yoktur.
- Site koşullarına uygun, düşük hızda kişisel kullanım içindir.
