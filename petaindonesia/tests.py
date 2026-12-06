import json
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from .models import Kabkota, Kecamatan, Provinsi


class HalamanPetaTest(TestCase):
    def test_beranda_menautkan_semua_halaman(self):
        resp = self.client.get("/")
        self.assertTemplateUsed(resp, "petaindonesia/beranda.html")
        for url in ["/welcome/", "/petasatu/", "/petadua/", "/gempabumi/", "/gempabumi/api/",
                    "/petaindonesia/peta01/", "/petaindonesia/peta02/", "/petaindonesia/peta03/",
                    "/petaindonesia/provinsi/", "/petaindonesia/petani_jawa/",
                    "/admin/", "/petaindonesia/wilayah/", "/petaindonesia/wilayah/api/provinsi/",
                    "/petaindonesia/wilayah/api/batas/"]:
            self.assertContains(resp, f'href="{url}"')

    def test_identitas_mahasiswa_tampil(self):
        for url in ["/", "/petaindonesia/provinsi/", "/petaindonesia/petani_jawa/",
                    "/petaindonesia/wilayah/"]:
            resp = self.client.get(url)
            for teks in ["Eko Muchamad Haryono", "0110223079", "Teknik Informatika",
                         "Semester 7" if url != "/" else "<dd>7</dd>",
                         "Angkatan 2023" if url != "/" else "<dd>2023</dd>"]:
                self.assertContains(resp, teks)

    def test_welcome(self):
        resp = self.client.get("/welcome/")
        self.assertContains(resp, "Selamat Datang di Situs Kami !")

    def test_petasatu_memakai_template(self):
        resp = self.client.get("/petasatu/")
        self.assertTemplateUsed(resp, "petaindonesia/petasatu.html")

    def test_petadua_mengirim_lima_kota(self):
        resp = self.client.get("/petadua/")
        self.assertEqual(len(resp.context["kota"]), 5)
        self.assertContains(resp, 'id="data-kota"')

    def test_referrer_policy_untuk_tile_osm(self):
        resp = self.client.get("/petasatu/")
        self.assertEqual(resp["Referrer-Policy"], "strict-origin-when-cross-origin")


def baca_static(nama):
    """Baca file JSON dari STATICFILES_DIRS seperti yang dilayani runserver."""
    path = finders.find(f"json/{nama}")
    assert path, f"static/json/{nama} tidak ditemukan"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class PraktikumLeafletTest(TestCase):
    def test_peta01_02_03_memakai_template(self):
        for n in ("01", "02", "03"):
            resp = self.client.get(f"/petaindonesia/peta{n}/")
            self.assertTemplateUsed(resp, f"petaindonesia/peta{n}.html")

    def test_halaman_praktikum8_responsif(self):
        # Tanpa meta viewport, peramban ponsel merender halaman selebar 980 px lalu mengecilkannya
        for url in ["/", "/petaindonesia/peta01/", "/petaindonesia/peta02/",
                    "/petaindonesia/peta03/", "/petaindonesia/provinsi/",
                    "/petaindonesia/petani_jawa/"]:
            resp = self.client.get(url)
            self.assertContains(resp, 'name="viewport" content="width=device-width, initial-scale=1.0"')
        for url in ["/petaindonesia/provinsi/", "/petaindonesia/petani_jawa/"]:
            self.assertContains(self.client.get(url), "@media (max-width: 700px)")

    def test_peta03_memuat_objek_geojson(self):
        resp = self.client.get("/petaindonesia/peta03/")
        self.assertContains(resp, "L.geoJSON(loi")
        self.assertContains(resp, "Kampus A STT-NF")

    def test_peta_provinsi_memuat_provinces_json_dari_static(self):
        resp = self.client.get("/petaindonesia/provinsi/")
        self.assertTemplateUsed(resp, "petaindonesia/peta_provinsi.html")
        self.assertContains(resp, '"/static/json/provinces.json"')

    def test_provinces_json_berisi_34_provinsi(self):
        data = baca_static("provinces.json")
        self.assertEqual(len(data), 34)
        for p in data:
            self.assertTrue(-11 < p["latitude"] < 6, p["name"])
            self.assertTrue(95 < p["longitude"] < 141, p["name"])


class PraktikumMandiriTest(TestCase):
    KODE = ["31", "32", "33", "34", "35", "36"]

    def test_halaman_petani_jawa(self):
        resp = self.client.get("/petaindonesia/petani_jawa/")
        self.assertTemplateUsed(resp, "petaindonesia/petani_jawa.html")
        self.assertEqual(resp.context["kode_provinsi"], self.KODE)
        self.assertContains(resp, 'id="kode-provinsi"')
        self.assertContains(resp, '"/static/json/"')

    def test_kode_csv_cocok_dengan_nama_file_geojson(self):
        petani = baca_static("petani_jawa.json")
        self.assertEqual(sorted(str(d["kode"]) for d in petani), self.KODE)
        for kode in self.KODE:
            gj = baca_static(f"{kode}.geojson")
            self.assertEqual(gj["type"], "FeatureCollection")
            self.assertIn(gj["features"][0]["geometry"]["type"], ("Polygon", "MultiPolygon"))

    def test_nilai_hasil_konversi_berupa_angka(self):
        # csvjson.com hanya mengubah teks menjadi angka bila formatnya 1234.56
        for d in baca_static("petani_jawa.json"):
            for k in ("luas_km2", "populasi", "jumlah_petani", "luas_panen_padi_ha"):
                self.assertIsInstance(d[k], (int, float), f"{d['nama']} {k}")

    def test_total_sama_dengan_tabel_pulau_jawa(self):
        petani = baca_static("petani_jawa.json")
        total = {k: round(sum(d[k] for d in petani), 2)
                 for k in ("luas_km2", "populasi", "jumlah_petani", "luas_panen_padi_ha")}
        self.assertEqual(total, {"luas_km2": 132621.99, "populasi": 156927800,
                                 "jumlah_petani": 14198720, "luas_panen_padi_ha": 5043689.51})


# --- Praktikum 9: PostgreSQL + PostGIS, model wilayah, dan Django Administration ---------

SQL_DIR = Path(settings.BASE_DIR) / "data" / "sql"

# Persegi sederhana di sekitar Jakarta untuk menguji query PostGIS tanpa memuat GeoJSON asli
POLIGON_UJI = "MULTIPOLYGON(((106.6 -6.4, 107.0 -6.4, 107.0 -6.0, 106.6 -6.0, 106.6 -6.4)))"


def isi_wilayah_uji():
    jkt = Provinsi.objects.create(id=31, name="DKI JAKARTA", alt_name="DKI JAKARTA",
                                  latitude=-6.211544, longitude=106.845172)
    aceh = Provinsi.objects.create(id=11, name="ACEH", alt_name="ACEH", latitude=4.36855, longitude=97.0253)
    jaksel = Kabkota.objects.create(id=3171, province=jkt, name="KOTA JAKARTA SELATAN",
                                    alt_name="KOTA JAKARTA SELATAN", latitude=-6.266, longitude=106.8135)
    Kabkota.objects.create(id=1101, province=aceh, name="KABUPATEN SIMEULUE",
                           alt_name="KABUPATEN SIMEULUE", latitude=2.61667, longitude=96.08333)
    Kecamatan.objects.create(id=3171010, regency=jaksel, name="JAGAKARSA", alt_name="Jagakarsa",
                             latitude=-6.33417, longitude=106.82305)
    Kecamatan.objects.create(id=3171020, regency=jaksel, name="PASAR MINGGU", alt_name="Pasar Minggu",
                             latitude=0, longitude=0)


class ModelWilayahTest(TestCase):
    def test_model_dipetakan_ke_tabel_sql_github(self):
        self.assertEqual(Provinsi._meta.db_table, "provinces")
        self.assertEqual(Kabkota._meta.db_table, "regencies")
        self.assertEqual(Kecamatan._meta.db_table, "districts")
        self.assertEqual(Kabkota._meta.get_field("province").column, "province_id")
        self.assertEqual(Kecamatan._meta.get_field("regency").column, "regency_id")

    def test_skrip_insert_github_dapat_dijalankan(self):
        # Kolom model harus cocok dengan INSERT INTO ... (id, name, alt_name, latitude, longitude)
        with connection.cursor() as cur:
            for nama in ("provinces", "regencies", "districts"):
                cur.execute((SQL_DIR / f"insert_{nama}.sql").read_text(encoding="utf-8"))
        self.assertEqual(Provinsi.objects.count(), 34)
        self.assertEqual(Kabkota.objects.count(), 514)
        self.assertEqual(Kecamatan.objects.count(), 7071)
        aceh = Provinsi.objects.get(pk=11)
        self.assertEqual((str(aceh), aceh.latitude, aceh.longitude), ("ACEH", 4.36855, 97.0253))
        self.assertEqual(Kabkota.objects.get(pk=1101).province, aceh)
        self.assertEqual(Provinsi.objects.get(pk=35).kabkota.count(), 38)

    def test_skrip_insert_tidak_menjalankan_drop_table(self):
        for nama in ("provinces", "regencies", "districts"):
            baris = (SQL_DIR / f"insert_{nama}.sql").read_text(encoding="utf-8").splitlines()
            perintah = [b for b in baris if b.strip() and not b.startswith("--")]
            self.assertTrue(all(b.startswith(f"INSERT INTO {nama} ") for b in perintah), nama)

    def test_hapus_provinsi_ikut_menghapus_kabkota_dan_kecamatan(self):
        isi_wilayah_uji()
        Provinsi.objects.get(pk=31).delete()   # on_delete=CASCADE
        self.assertFalse(Kabkota.objects.filter(province_id=31).exists())
        self.assertFalse(Kecamatan.objects.filter(regency_id=3171).exists())
        self.assertTrue(Kabkota.objects.filter(pk=1101).exists())


class AdminWilayahTest(TestCase):
    def setUp(self):
        isi_wilayah_uji()
        self.admin = User.objects.create_superuser("superadmin", "superadmin@webgis.com", "123456")
        self.client.force_login(self.admin)

    def test_halaman_admin_menampilkan_model_wilayah(self):
        resp = self.client.get("/admin/")
        for teks in ["Panel Admin Aplikasi Saya", "Selamat Datang di Dashboard Manajemen",
                     "Daftar Provinsi", "Daftar Kabupaten/Kota", "Daftar Kecamatan"]:
            self.assertContains(resp, teks)

    def test_daftar_pencarian_dan_filter(self):
        for url in ["/admin/petaindonesia/provinsi/", "/admin/petaindonesia/kabkota/",
                    "/admin/petaindonesia/kecamatan/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        resp = self.client.get("/admin/petaindonesia/kabkota/", {"q": "SIMEULUE"})
        self.assertContains(resp, "KABUPATEN SIMEULUE")
        self.assertNotContains(resp, "KOTA JAKARTA SELATAN")
        resp = self.client.get("/admin/petaindonesia/kabkota/", {"province__id__exact": 31})
        self.assertContains(resp, "KOTA JAKARTA SELATAN")
        self.assertNotContains(resp, "KABUPATEN SIMEULUE")

    def test_crud_kabkota_lewat_admin(self):
        url = "/admin/petaindonesia/kabkota/"
        data = {"id": 3199, "province": 31, "name": "KOTA UJI", "alt_name": "KOTA UJI",
                "latitude": -6.2, "longitude": 106.8}
        resp = self.client.post(url + "add/", data)                                      # Create
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Kabkota.objects.get(pk=3199).province_id, 31)
        self.assertContains(self.client.get(url + "3199/change/"), "KOTA UJI")           # Read
        resp = self.client.post(url + "3199/change/", {**data, "name": "KOTA UJI BARU"})  # Update
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Kabkota.objects.get(pk=3199).name, "KOTA UJI BARU")
        resp = self.client.post(url + "3199/delete/", {"post": "yes"})                   # Delete
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Kabkota.objects.filter(pk=3199).exists())

    def test_form_kecamatan_memakai_autocomplete_kabkota(self):
        resp = self.client.get("/admin/petaindonesia/kecamatan/add/")
        self.assertContains(resp, "admin-autocomplete")


class PetaWilayahTest(TestCase):
    def setUp(self):
        isi_wilayah_uji()
        with connection.cursor() as cur:
            cur.execute("INSERT INTO provinsi (id, nama, geom) VALUES (31, 'DKI JAKARTA', "
                        "ST_GeomFromText(%s, 4326))", [POLIGON_UJI])

    def test_halaman_peta_wilayah(self):
        resp = self.client.get("/petaindonesia/wilayah/")
        self.assertTemplateUsed(resp, "petaindonesia/peta_wilayah.html")
        self.assertEqual(resp.context["jumlah"], {"provinsi": 2, "kabkota": 2, "kecamatan": 2})
        self.assertContains(resp, 'name="viewport" content="width=device-width, initial-scale=1.0"')
        self.assertContains(resp, "@media (max-width: 700px)")
        self.assertContains(resp, '"/petaindonesia/wilayah/api/provinsi/"')

    def test_api_provinsi_berupa_geojson_bujur_lintang(self):
        data = self.client.get("/petaindonesia/wilayah/api/provinsi/").json()
        self.assertEqual(data["type"], "FeatureCollection")
        aceh, jkt = data["features"]
        self.assertEqual(jkt["geometry"]["coordinates"], [106.845172, -6.211544])
        self.assertEqual(jkt["properties"]["jumlah_kabkota"], 1)

    def test_api_kabkota_dan_kecamatan(self):
        data = self.client.get("/petaindonesia/wilayah/api/provinsi/31/kabkota/").json()
        self.assertEqual([f["properties"]["name"] for f in data["features"]], ["KOTA JAKARTA SELATAN"])
        self.assertEqual(data["features"][0]["properties"]["jumlah_kecamatan"], 2)
        data = self.client.get("/petaindonesia/wilayah/api/kabkota/3171/kecamatan/").json()
        self.assertEqual(len(data["features"]), 1)          # PASAR MINGGU (0, 0) tidak digambar
        self.assertEqual(data["tanpa_koordinat"], 1)
        self.assertEqual(data["kabkota"]["province_id"], 31)
        self.assertEqual(self.client.get("/petaindonesia/wilayah/api/provinsi/99/kabkota/").status_code, 404)

    def test_api_cari_memakai_st_contains(self):
        # Titik contoh modul: ST_MakePoint(106.8456, -6.2088) -> 31 DKI JAKARTA
        data = self.client.get("/petaindonesia/wilayah/api/cari/", {"lat": -6.2088, "lon": 106.8456}).json()
        self.assertEqual(data["provinsi"]["id"], 31)
        self.assertEqual(data["provinsi"]["name"], "DKI JAKARTA")
        self.assertEqual(data["kabkota_terdekat"]["name"], "KOTA JAKARTA SELATAN")
        self.assertAlmostEqual(data["kabkota_terdekat"]["jarak_km"], 7.2, delta=0.5)

    def test_api_cari_di_luar_poligon_dan_parameter_salah(self):
        data = self.client.get("/petaindonesia/wilayah/api/cari/", {"lat": 2.6, "lon": 96.1}).json()
        self.assertIsNone(data["provinsi"])
        self.assertEqual(data["kabkota_terdekat"]["name"], "KABUPATEN SIMEULUE")
        self.assertEqual(self.client.get("/petaindonesia/wilayah/api/cari/", {"lat": "x"}).status_code, 400)
        self.assertEqual(self.client.get("/petaindonesia/wilayah/api/cari/",
                                         {"lat": 95, "lon": 10}).status_code, 400)

    def test_api_batas_dari_tabel_postgis(self):
        data = self.client.get("/petaindonesia/wilayah/api/batas/").json()
        self.assertEqual(len(data["features"]), 1)
        self.assertEqual(data["features"][0]["geometry"]["type"], "MultiPolygon")
        self.assertEqual(data["features"][0]["properties"]["nama"], "DKI JAKARTA")

    def test_perintah_muat_batas_provinsi(self):
        call_command("muat_batas_provinsi", "31", "34", stdout=StringIO())
        with connection.cursor() as cur:
            cur.execute("SELECT id FROM provinsi WHERE ST_Contains(geom, "
                        "ST_SetSRID(ST_MakePoint(110.3695, -7.7956), 4326))")   # Kota Yogyakarta
            self.assertEqual(cur.fetchall(), [(34,)])
            cur.execute("SELECT bool_and(ST_IsValid(geom)), count(*) FROM provinsi")
            self.assertEqual(cur.fetchone(), (True, 2))
