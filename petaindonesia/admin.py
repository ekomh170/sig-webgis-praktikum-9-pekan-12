from django.contrib import admin

from .models import Kabkota, Kecamatan, Provinsi

# Judul halaman Django Administration (sesuai tampilan pada modul)
admin.site.site_header = "Panel Admin Aplikasi Saya"
admin.site.site_title = "Admin WebGIS"
admin.site.index_title = "Selamat Datang di Dashboard Manajemen"


@admin.register(Provinsi)
class ProvinsiAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'alt_name', 'latitude', 'longitude')
    search_fields = ('id', 'name', 'alt_name')
    ordering = ('id',)


@admin.register(Kabkota)
class KabkotaAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'province', 'latitude', 'longitude')
    list_filter = ('province',)
    search_fields = ('id', 'name', 'alt_name')
    list_select_related = ('province',)   # nama provinsi diambil dengan JOIN, bukan 1 query per baris
    ordering = ('id',)


@admin.register(Kecamatan)
class KecamatanAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'regency', 'latitude', 'longitude')
    list_filter = ('regency__province',)
    search_fields = ('id', 'name', 'alt_name', 'regency__name')
    list_select_related = ('regency',)
    # 514 kabupaten/kota terlalu banyak untuk dropdown biasa: pakai kotak pencarian (autocomplete)
    autocomplete_fields = ('regency',)
    ordering = ('id',)
