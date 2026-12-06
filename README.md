# WebGIS Django Praktikum 9 SIG (Pekan 12)

Menghubungkan aplikasi WebGIS Django 6.1 dengan database PostgreSQL 19 + PostGIS 3.7: data
provinsi, kabupaten/kota, dan kecamatan disimpan di database `dbwebgis`, dikelola (CRUD) lewat
Django Administration, lalu ditampilkan di peta Leaflet. Project `webumkm` melanjutkan Praktikum 8
dan berisi dua app: `petaindonesia` dan `gempabumi`.

## Yang baru di Praktikum 9

| Bagian                | Isi                                                                                                                                                         |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Koneksi database      | `ENGINE = django.db.backends.postgresql` (driver `psycopg2-binary`), database `dbwebgis`                                                                    |
| Model                 | `Provinsi` (tabel `provinces`), `Kabkota` (`regencies`, FK ke provinsi), `Kecamatan` (`districts`, FK ke kabupaten/kota)                                    |
| Data                  | Skrip INSERT dari [yusufsyaifudin/wilayah-indonesia](https://github.com/yusufsyaifudin/wilayah-indonesia): 34 provinsi, 514 kabupaten/kota, 7.071 kecamatan |
| Django Administration | CRUD ketiga model, pencarian, filter per provinsi, autocomplete kabupaten/kota pada form kecamatan                                                          |
| PostGIS               | Tabel `provinsi` (geometry MultiPolygon SRID 4326, indeks GiST) berisi poligon 6 provinsi Pulau Jawa                                                        |
| Halaman peta          | `/petaindonesia/wilayah/`: telusuri provinsi, kabupaten/kota, kecamatan; klik peta untuk query `ST_Contains`                                                |

| URL                                                  | Isi                                                                                    |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `/admin/`                                            | Django Administration (judul "Panel Admin Aplikasi Saya")                              |
| `/petaindonesia/wilayah/`                            | Peta wilayah dari PostgreSQL + PostGIS                                                 |
| `/petaindonesia/wilayah/api/provinsi/`               | 34 provinsi (GeoJSON) beserta jumlah kabupaten/kota                                    |
| `/petaindonesia/wilayah/api/provinsi/<id>/kabkota/`  | Kabupaten/kota satu provinsi (GeoJSON)                                                 |
| `/petaindonesia/wilayah/api/kabkota/<id>/kecamatan/` | Kecamatan satu kabupaten/kota (GeoJSON)                                                |
| `/petaindonesia/wilayah/api/batas/`                  | Poligon provinsi dari PostGIS (`ST_AsGeoJSON` + `ST_SimplifyPreserveTopology`)         |
| `/petaindonesia/wilayah/api/cari/?lat=..&lon=..`     | Provinsi yang memuat titik (`ST_Contains`) dan kabupaten/kota terdekat (`ST_Distance`) |

Halaman Praktikum 7 dan 8 tetap tersedia; daftar lengkapnya ada di beranda (`/`).

## Menyiapkan database

1. Pasang PostgreSQL (EDB) beserta pgAdmin 4, lalu ekstensi PostGIS (StackBuilder, kategori
   Spatial Extensions, atau bundle zip dari download.osgeo.org/postgis/windows).
2. Di pgAdmin 4 buat database `dbwebgis` (owner `postgres`).
3. Jalankan migrasi (langkah di bawah). Migrasi `0004` menjalankan `CREATE EXTENSION IF NOT EXISTS
postgis` dan membuat tabel `provinsi` beserta indeks GiST.
4. Isi data wilayah dengan menjalankan `data/sql/insert_provinces.sql`, `insert_regencies.sql`, lalu
   `insert_districts.sql` di Query Tool pgAdmin 4 (urutannya penting karena ada foreign key).
5. Muat poligon provinsi Pulau Jawa: `python manage.py muat_batas_provinsi`.

File di `data/sql` hanya berisi baris INSERT. File asli di GitHub diakhiri bagian `+migrate Down`
berisi `DROP TABLE IF EXISTS ...`; bila file asli dijalankan utuh di Query Tool, tabelnya ikut terhapus.

Pengaturan koneksi bawaan: database `dbwebgis`, user `postgres`, password `password123`, host
`localhost`, port `5432`. Nilainya bisa diganti lewat environment variable `DB_NAME`, `DB_USER`,
`DB_PASSWORD`, `DB_HOST`, dan `DB_PORT` tanpa mengubah kode.

## Menjalankan (Windows)

Butuh Python 3.12 atau lebih baru (syarat Django 6.1). Cek dulu `python --version`. Kalau hasilnya 3.11 atau
lebih lama, buat venv dengan Python 3.12+ lain, misalnya `py -3.13 -m venv webgis` atau path lengkap
`python.exe`-nya. Jangan menjalankan `python -m venv webgis` dengan Python lama di folder yang sudah punya venv:
venv itu akan ditimpa dan Django gagal dengan galat `cannot import name 'markcoroutinefunction' from 'inspect'`.

```
git clone https://github.com/ekomh170/sig-webgis-praktikum-9-pekan-12.git
cd sig-webgis-praktikum-9-pekan-12
python -m venv webgis
webgis\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Buka http://localhost:8000/admin/ untuk CRUD data wilayah atau http://localhost:8000/petaindonesia/wilayah/
untuk peta.

## Pengujian

```
python manage.py test
```

Pengujian berjalan di database `test_dbwebgis` yang dibuat otomatis, jadi user PostgreSQL perlu hak
membuat database dan ekstensi PostGIS harus sudah terpasang di server.

## Catatan data

Validasi dengan PostGIS menemukan beberapa koordinat yang perlu diwaspadai pada data sumber:
latitude DKI Jakarta dan DI Yogyakarta bertanda positif (sudah diperbaiki lewat Django Administration
di database praktikum), titik Kabupaten Kulon Progo berada 10,6 km di luar poligon DI Yogyakarta,
104 kecamatan berkoordinat (0, 0), kecamatan Lian Vitu (Maluku) berada di sekitar Phuket, dan
kecamatan Sukasari milik Kota Bandung berkoordinat di Kota Bogor. Halaman peta tidak menggambar
kecamatan berkoordinat (0, 0).

Sumber data: data wilayah dari yusufsyaifudin/wilayah-indonesia; poligon provinsi Pulau Jawa dari
bahan praktikum; luas panen padi 2024 dari BPS; peta dasar &copy; OpenStreetMap contributors dan Esri;
data gempa dari BMKG, https://data.bmkg.go.id/gempabumi/ (wajib mencantumkan BMKG sebagai sumber data).

## Dukung Proyek Ini

Kalau repository ini membantu belajarmu, kamu bisa mendukung lewat GitHub Sponsors:

[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/ekomh170)

Memberi ⭐ pada repository ini juga sudah sangat membantu.

> **Catatan:** Dibuat oleh **Eko Muchamad Haryono** ([@ekomh170](https://github.com/ekomh170)) untuk Praktikum 9 mata kuliah Sistem Informasi Geografis, STT Terpadu Nurul Fikri. Silakan dipakai sebagai referensi belajar dan cantumkan nama pembuat bila menyalin sebagian kode.
