# Admin-Panel-Finder

Gelişmiş, çok iş parçacıklı (multithread) admin panel bulucu — tamamı Türkçe.

Bu araç `wordlist.txt` içerisindeki yolları hedef domain(ler) ile birleştirerek admin/login paneli arar. Hızlı, basit ve kullanışlı olacak şekilde tasarlanmıştır.

---

## Özellikler
- Çoklu domain desteği (tek domain veya domain listesinden tarama)
- Çok iş parçacıklı tarama (hızlı sonuç)
- HTTP HEAD ve gerektiğinde GET kullanarak mantıklı testler
- Basit içerik analizi ile "admin/login" gösterge tespiti
- Sonuçları dosyaya kaydetme
- Türkçe CLI ve açıklamalar

---

## Kurulum
```bash
pip install -r src/Admin-Panel-Finder/requirements.txt
```

---

## Kullanım
Tek domain tarama:

```bash
python src/Admin-Panel-Finder/main.py -d example.com -w src/Admin-Panel-Finder/wordlist.txt -t 40 -o results.txt
```

Domain listesi ile tarama (her satır bir domain):

```bash
python src/Admin-Panel-Finder/main.py -D domains.txt -w src/Admin-Panel-Finder/wordlist.txt -t 60 -o results.txt
```

Eğer `-d` veya `-D` verilmezse interaktif moda girer ve kullanıcıdan hedef istenir.

---

## Örnek Terminal "Screenshot" (Araç çalışırken görebileceğiniz örnek çıktı)

```
Hedef domain sayısı: 1 | Her domain için yol sayısı: 482
[0%] 0/482 taranıyor...
Bulundu: http://example.com/admin | HTTP: 200 (içerik analizi: admin)
[10%] 48/482 taranıyor...
Bulundu: http://example.com/wp-admin | HTTP: 302 
...
Tarama tamamlandı.
Toplam bulunan: 2 sonuç. Kaydedilen dosya: results.txt
```

---

## Wordlist
`wordlist.txt` dosyası zaten projede mevcut. Kendi wordlist'inizi kullanmak isterseniz `-w` parametresiyle belirtebilirsiniz.

---

## Tavsiyeler
- `threads` değerini cihazınızın ağ kapasitesine göre ayarlayın (çok yüksek değer bazı sunucularda engellenmeye yol açabilir).
- Tarama yaparken hedeflerinize karşı yetkisiz tarama/yapılandırma değişiklikleri yapmayın — yalnızca izin verilen hedeflerde kullanın.

---

## Lisans
Projenin lisansı proje kökündeki `LICENSE` dosyasında bulunur.
