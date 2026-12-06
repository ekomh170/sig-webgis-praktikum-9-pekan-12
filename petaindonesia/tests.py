import json

from django.contrib.staticfiles import finders
from django.test import TestCase


class HalamanPetaTest(TestCase):
    def test_beranda_menautkan_semua_halaman(self):
        resp = self.client.get("/")
        self.assertTemplateUsed(resp, "petaindonesia/beranda.html")
        for url in ["/welcome/", "/petasatu/", "/petadua/", "/gempabumi/", "/gempabumi/api/",
                    "/petaindonesia/peta01/", "/petaindonesia/peta02/", "/petaindonesia/peta03/",
                    "/petaindonesia/provinsi/", "/petaindonesia/petani_jawa/"]:
            self.assertContains(resp, f'href="{url}"')

    def test_identitas_mahasiswa_tampil(self):
        for url in ["/", "/petaindonesia/provinsi/", "/petaindonesia/petani_jawa/"]:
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
