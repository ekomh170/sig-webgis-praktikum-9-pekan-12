from django.shortcuts import render
from django.http import HttpResponse


def welcome(request):
    return HttpResponse("<h1>Selamat Datang di Situs Kami !</h1>")


# Identitas mahasiswa, ditampilkan di beranda dan di panel halaman peta.
IDENTITAS = {
    "nama": "Eko Muchamad Haryono",
    "nim": "0110223079",
    "prodi": "Teknik Informatika",
    "semester": 7,
    "angkatan": 2023,
}


# Daftar halaman untuk beranda (alamat "/"), urut sesuai modul.
# grup = praktikum asal halaman, tag = jenis latihan (ditampilkan sebagai label).
HALAMAN = [
    {"url": "/welcome/", "grup": "Praktikum 7", "tag": "Latihan", "judul": "Welcome",
     "isi": "Teks sambutan langsung dari view (HttpResponse)."},
    {"url": "/petasatu/", "grup": "Praktikum 7", "tag": "Latihan", "judul": "Peta Indonesia",
     "isi": "Peta Leaflet dengan marker Jakarta."},
    {"url": "/petadua/", "grup": "Praktikum 7", "tag": "Mandiri", "judul": "Latihan Mandiri 1: Peta Jabodetabek",
     "isi": "Lima kota dengan panel pilih kota dan kepadatan penduduk."},
    {"url": "/gempabumi/", "grup": "Praktikum 7", "tag": "Mandiri", "judul": "Latihan Mandiri 2: Gempa Terkini BMKG",
     "isi": "15 gempa M 5.0+ terkini dari BMKG di peta."},
    {"url": "/gempabumi/api/", "grup": "Praktikum 7", "tag": "API", "judul": "API Gempa (JSON)",
     "isi": "Data gempa yang sudah diolah, dalam format JSON."},
    # Praktikum 8
    {"url": "/petaindonesia/peta01/", "grup": "Praktikum 8", "tag": "Latihan", "judul": "Peta 01: Peta Dasar Leaflet",
     "isi": "Peta OpenStreetMap dengan L.map dan L.tileLayer."},
    {"url": "/petaindonesia/peta02/", "grup": "Praktikum 8", "tag": "Latihan", "judul": "Peta 02: Marker, Circle, Polygon",
     "isi": "Menambah marker, lingkaran, poligon, dan popup."},
    {"url": "/petaindonesia/peta03/", "grup": "Praktikum 8", "tag": "Latihan", "judul": "Peta 03: Objek GeoJSON",
     "isi": "Titik Kampus A STT-NF dari objek GeoJSON."},
    {"url": "/petaindonesia/provinsi/", "grup": "Praktikum 8", "tag": "Praktikum", "judul": "Praktikum: Peta Provinsi Indonesia",
     "isi": "34 provinsi dari static/json/provinces.json."},
    {"url": "/petaindonesia/petani_jawa/", "grup": "Praktikum 8", "tag": "Mandiri", "judul": "Praktikum Mandiri: Petani di Pulau Jawa",
     "isi": "Poligon GeoJSON 6 provinsi + data petani_jawa.json (choropleth)."},
    # Praktikum 9
    {"url": "/admin/", "grup": "Praktikum 9", "tag": "Admin", "judul": "Django Administration: CRUD Wilayah",
     "isi": "Kelola Provinsi, Kabupaten/Kota, dan Kecamatan yang tersimpan di PostgreSQL."},
    {"url": "/petaindonesia/wilayah/", "grup": "Praktikum 9", "tag": "Praktikum", "judul": "Peta Wilayah dari PostgreSQL + PostGIS",
     "isi": "Telusuri provinsi, kab/kota, kecamatan; klik peta untuk query ST_Contains."},
    {"url": "/petaindonesia/wilayah/api/provinsi/", "grup": "Praktikum 9", "tag": "API", "judul": "API Provinsi (GeoJSON)",
     "isi": "34 provinsi dari tabel provinces lewat Django ORM."},
    {"url": "/petaindonesia/wilayah/api/batas/", "grup": "Praktikum 9", "tag": "API", "judul": "API Batas Provinsi PostGIS (GeoJSON)",
     "isi": "Poligon dari tabel provinsi, ST_AsGeoJSON + ST_SimplifyPreserveTopology."},
]


def beranda(request):
    return render(request, "petaindonesia/beranda.html", {"halaman": HALAMAN, "identitas": IDENTITAS})

# Create your views here.
