from django.urls import path
from . import views, view_peta, view_wilayah

urlpatterns = [
    path('', views.beranda, name='beranda'),
    path('welcome/', views.welcome, name='welcome'),
    path('petasatu/', view_peta.petasatu, name='petasatu'),
    path('petadua/', view_peta.petadua, name='petadua'),
    # Praktikum 8: Leaflet.js lanjutan
    path('petaindonesia/peta01/', view_peta.peta01, name='peta01'),
    path('petaindonesia/peta02/', view_peta.peta02, name='peta02'),
    path('petaindonesia/peta03/', view_peta.peta03, name='peta03'),
    path('petaindonesia/provinsi/', view_peta.peta_provinsi, name='peta_provinsi'),
    path('petaindonesia/petani_jawa/', view_peta.petani_jawa, name='petani_jawa'),
    # Praktikum 9: data wilayah dari PostgreSQL + PostGIS
    path('petaindonesia/wilayah/', view_wilayah.peta_wilayah, name='peta_wilayah'),
    path('petaindonesia/wilayah/api/provinsi/', view_wilayah.api_provinsi, name='api_provinsi'),
    path('petaindonesia/wilayah/api/provinsi/<int:provinsi_id>/kabkota/',
         view_wilayah.api_kabkota, name='api_kabkota'),
    path('petaindonesia/wilayah/api/kabkota/<int:kabkota_id>/kecamatan/',
         view_wilayah.api_kecamatan, name='api_kecamatan'),
    path('petaindonesia/wilayah/api/batas/', view_wilayah.api_batas, name='api_batas'),
    path('petaindonesia/wilayah/api/cari/', view_wilayah.api_cari, name='api_cari'),
]
