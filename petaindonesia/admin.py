from django.contrib import admin

from .models import Provinsi

# Judul halaman Django Administration (sesuai tampilan pada modul)
admin.site.site_header = "Panel Admin Aplikasi Saya"
admin.site.site_title = "Admin WebGIS"
admin.site.index_title = "Selamat Datang di Dashboard Manajemen"


@admin.register(Provinsi)
class ProvinsiAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'alt_name', 'latitude', 'longitude')
    search_fields = ('id', 'name', 'alt_name')
    ordering = ('id',)
