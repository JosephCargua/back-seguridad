from django.db import models
from django.conf import settings
from django.utils import timezone


class FileActionLog(models.Model):
    ACTION_TYPES = [
        ('upload', 'Upload'),
        ('download', 'Download'),
        ('view', 'View'),
        ('delete', 'Delete'),
        ('share', 'Share'),
        ('permission_change', 'Permission Change'),
    ]

    file = models.ForeignKey(
        'files.File',
        on_delete=models.CASCADE,
        related_name='action_logs'
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='file_actions'
    )
    
    action_type = models.CharField(max_length=20, choices=ACTION_TYPES)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.action_type} - {self.file.file_name} by {self.user.username}"


class UserSession(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sessions'
    )
    
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-last_activity_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.session_key}"


class LoginAttempt(models.Model):
    email = models.EmailField()
    success = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    
    attempt_time = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-attempt_time']
    
    def __str__(self):
        return f"{self.email} - {'Success' if self.success else 'Failed'} - {self.attempt_time}"


class DownloadHistory(models.Model):
    file = models.ForeignKey(
        'files.File',
        on_delete=models.CASCADE,
        related_name='download_history'
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='downloads'
    )
    
    download_time = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    download_count = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-download_time']
        unique_together = ['file', 'user']
    
    def __str__(self):
        return f"{self.file.file_name} downloaded by {self.user.username}"

