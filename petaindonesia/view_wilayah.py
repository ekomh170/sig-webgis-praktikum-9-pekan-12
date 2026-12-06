"""Praktikum 9: peta wilayah yang datanya dibaca dari database PostgreSQL + PostGIS.

- Titik provinsi, kabupaten/kota, dan kecamatan diambil lewat Django ORM (model Provinsi,
  Kabkota, Kecamatan) dan dikirim ke Leaflet sebagai GeoJSON.
- Poligon batas provinsi dan pencarian "titik ini masuk provinsi mana" memakai fungsi
  spasial PostGIS (ST_Contains, ST_MakePoint, ST_Distance, ST_AsGeoJSON) lewat SQL mentah,
  karena tabel provinsi berkolom geometry tidak dipetakan ke model.
"""
import json

from django.db import connection
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import Kabkota, Kecamatan, Provinsi
from .views import IDENTITAS

# Toleransi penyederhanaan poligon (derajat). 0,005 derajat ~ 550 m: tidak terlihat pada
# skala pulau, tetapi memangkas 3,4 MB GeoJSON asli menjadi puluhan KB.
# ST_Multi menjaga tipe tetap MultiPolygon: penyederhanaan MultiPolygon satu bagian menghasilkan Polygon.
TOLERANSI_BATAS = 0.005

SQL_BATAS = """
    SELECT b.id, b.nama, ST_AsGeoJSON(ST_Multi(ST_SimplifyPreserveTopology(b.geom, %s)), 5),
           ROUND((ST_Area(b.geom::geography) / 1e6)::numeric, 2)
    FROM provinsi b
    ORDER BY b.id
"""

# Sama dengan contoh query spasial pada modul: provinsi yang mencakup koordinat tertentu.
SQL_CARI_PROVINSI = """
    SELECT b.id, COALESCE(p.name, b.nama),
           ROUND((ST_Area(b.geom::geography) / 1e6)::numeric, 2)
    FROM provinsi b
    LEFT JOIN provinces p ON p.id = b.id
    WHERE ST_Contains(b.geom, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
"""

SQL_KABKOTA_TERDEKAT = """
    SELECT r.id, r.name, p.name,
           ST_Distance(ST_SetSRID(ST_MakePoint(r.longitude, r.latitude), 4326)::geography,
                       ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) / 1000 AS jarak_km
    FROM regencies r
    JOIN provinces p ON p.id = r.province_id
    ORDER BY jarak_km
    LIMIT 1
"""


def _titik(obj, **properti):
    """Satu baris tabel wilayah (latitude, longitude) menjadi Feature GeoJSON."""
    return {
        "type": "Feature",
        # GeoJSON memakai urutan [bujur, lintang]
        "geometry": {"type": "Point", "coordinates": [obj.longitude, obj.latitude]},
        "properties": {"id": obj.id, "name": obj.name, **properti},
    }


def _koleksi(fitur, **tambahan):
    return JsonResponse({"type": "FeatureCollection", "features": fitur, **tambahan})


def peta_wilayah(request):
    context = {
        "identitas": IDENTITAS,
        "jumlah": {
            "provinsi": Provinsi.objects.count(),
            "kabkota": Kabkota.objects.count(),
            "kecamatan": Kecamatan.objects.count(),
        },
        "toleransi": TOLERANSI_BATAS,
    }
    return render(request, "petaindonesia/peta_wilayah.html", context)


def api_provinsi(request):
    qs = Provinsi.objects.annotate(jumlah_kabkota=Count("kabkota")).order_by("id")
    return _koleksi([_titik(p, jumlah_kabkota=p.jumlah_kabkota) for p in qs])


def api_kabkota(request, provinsi_id):
    provinsi = get_object_or_404(Provinsi, pk=provinsi_id)
    qs = provinsi.kabkota.annotate(jumlah_kecamatan=Count("kecamatan")).order_by("id")
    fitur = [_titik(k, jumlah_kecamatan=k.jumlah_kecamatan) for k in qs]
    return _koleksi(fitur, provinsi={"id": provinsi.id, "name": provinsi.name})


def api_kecamatan(request, kabkota_id):
    kabkota = get_object_or_404(Kabkota.objects.select_related("province"), pk=kabkota_id)
    semua = kabkota.kecamatan.order_by("id")
    # Sebagian kecamatan pada data sumber berkoordinat (0, 0), yaitu di Teluk Guinea: tidak digambar.
    ada_koordinat = semua.exclude(latitude=0, longitude=0)
    return _koleksi(
        [_titik(k) for k in ada_koordinat],
        kabkota={"id": kabkota.id, "name": kabkota.name,
                 "province_id": kabkota.province_id, "province": kabkota.province.name},
        tanpa_koordinat=semua.count() - ada_koordinat.count(),
    )


def api_batas(request):
    with connection.cursor() as cur:
        cur.execute(SQL_BATAS, [TOLERANSI_BATAS])
        baris = cur.fetchall()
    fitur = [
        {"type": "Feature", "geometry": json.loads(geom),
         "properties": {"id": id_, "nama": nama, "luas_km2": float(luas)}}
        for id_, nama, geom, luas in baris
    ]
    return _koleksi(fitur)


def api_cari(request):
    """Cari provinsi yang memuat titik (lat, lon) dan kabupaten/kota terdekat."""
    try:
        lat = float(request.GET["lat"])
        lon = float(request.GET["lon"])
    except (KeyError, ValueError):
        return JsonResponse({"error": "parameter lat dan lon wajib berupa angka"}, status=400)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return JsonResponse({"error": "koordinat di luar rentang WGS 84"}, status=400)

    with connection.cursor() as cur:
        cur.execute(SQL_CARI_PROVINSI, [lon, lat])   # ST_MakePoint(bujur, lintang)
        prov = cur.fetchone()
        cur.execute(SQL_KABKOTA_TERDEKAT, [lon, lat])
        dekat = cur.fetchone()

    return JsonResponse({
        "titik": {"lat": lat, "lon": lon},
        "provinsi": {"id": prov[0], "name": prov[1], "luas_km2": float(prov[2])} if prov else None,
        "kabkota_terdekat": (
            {"id": dekat[0], "name": dekat[1], "province": dekat[2], "jarak_km": round(dekat[3], 2)}
            if dekat else None
        ),
    })
