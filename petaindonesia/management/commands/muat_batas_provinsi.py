"""Memuat poligon batas provinsi dari static/json/<kode>.geojson ke tabel PostGIS `provinsi`.

Tabel `provinsi` (id, nama, geom MultiPolygon SRID 4326) dibuat lewat Query Tool pgAdmin 4
sesuai modul, dan juga oleh migrasi 0004 agar database baru langsung punya tabel yang sama.
Kolom id diisi kode BPS (31 = DKI Jakarta) sehingga sama dengan id pada tabel provinces.

Contoh:
    python manage.py muat_batas_provinsi            # 6 provinsi Pulau Jawa
    python manage.py muat_batas_provinsi 31 36      # hanya DKI Jakarta dan Banten
"""
import json

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from petaindonesia.view_peta import KODE_PROVINSI_JAWA

SQL_SIMPAN = """
    INSERT INTO provinsi (id, nama, geom)
    VALUES (%s, %s, ST_Multi(ST_CollectionExtract(
        ST_MakeValid(ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)), 3)))
    ON CONFLICT (id) DO UPDATE SET nama = EXCLUDED.nama, geom = EXCLUDED.geom
"""

SQL_RINGKASAN = """
    SELECT id, nama, ST_NPoints(geom), ST_IsValid(geom),
           ROUND((ST_Area(geom::geography) / 1e6)::numeric, 2)
    FROM provinsi WHERE id = ANY(%s) ORDER BY id
"""


class Command(BaseCommand):
    help = "Memuat poligon GeoJSON provinsi ke tabel PostGIS provinsi"

    def add_arguments(self, parser):
        parser.add_argument("kode", nargs="*", default=KODE_PROVINSI_JAWA,
                            help="kode provinsi = nama file GeoJSON di static/json")

    def handle(self, *args, **opts):
        kode_list = [str(k) for k in opts["kode"]]
        with transaction.atomic(), connection.cursor() as cur:
            for kode in kode_list:
                path = finders.find(f"json/{kode}.geojson")
                if not path:
                    raise CommandError(f"static/json/{kode}.geojson tidak ditemukan "
                                       f"(STATICFILES_DIRS = {settings.STATICFILES_DIRS})")
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                for fitur in data["features"]:
                    nama = fitur["properties"].get("name", kode)
                    cur.execute(SQL_SIMPAN, [int(kode), nama, json.dumps(fitur["geometry"])])
            cur.execute(SQL_RINGKASAN, [[int(k) for k in kode_list]])
            for id_, nama, titik, valid, luas in cur.fetchall():
                self.stdout.write(f"{id_} {nama:<14} {titik:>6} titik  valid={valid}  luas={luas} km2")
        self.stdout.write(self.style.SUCCESS(f"{len(kode_list)} poligon provinsi tersimpan di tabel provinsi"))
