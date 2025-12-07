from django.contrib import admin
from .models import File, FilePermission


@admin.register(File)
class FileAdmin(admin.ModelAdmin):
    list_display = ('file_name', 'user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('file_name', 'user__username')


@admin.register(FilePermission)
class FilePermissionAdmin(admin.ModelAdmin):
    list_display = ('file', 'granted_user', 'permission_type', 'granted_at')
    list_filter = ('permission_type', 'granted_at')

