from django.urls import path
from . import views, view_peta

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
]
