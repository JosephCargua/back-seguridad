from django.contrib import admin
from .models import FileActionLog, UserSession, LoginAttempt, DownloadHistory


@admin.register(FileActionLog)
class FileActionLogAdmin(admin.ModelAdmin):
    list_display = ('file', 'user', 'action_type', 'created_at')
    list_filter = ('action_type', 'created_at')
    search_fields = ('file__file_name', 'user__username')


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'created_at', 'last_activity_at')
    list_filter = ('created_at',)


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ('email', 'success', 'ip_address', 'attempt_time')
    list_filter = ('success', 'attempt_time')


@admin.register(DownloadHistory)
class DownloadHistoryAdmin(admin.ModelAdmin):
    list_display = ('file', 'user', 'download_count', 'download_time')
    list_filter = ('download_time',)

