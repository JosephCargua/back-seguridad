from django.db import models
from django.conf import settings
from django.utils import timezone


class File(models.Model):
    PERMISSION_TYPES = [
        ('view', 'View'),
        ('download', 'Download'),
        ('both', 'Both'),
        ('none', 'None'),
    ]

    file_name = models.CharField(max_length=255)
    file_path = models.FileField(upload_to='files/')
    file_hash = models.CharField(max_length=64, blank=True, null=True)
    signature = models.TextField(blank=True, null=True)
    pdf_password = models.CharField(max_length=255, blank=True, null=True)
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_files'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.file_name} - {self.user.username}"


class FilePermission(models.Model):
    PERMISSION_TYPES = [
        ('view', 'View'),
        ('download', 'Download'),
        ('both', 'Both'),
        ('none', 'None'),
    ]

    file = models.ForeignKey(
        File,
        on_delete=models.CASCADE,
        related_name='permissions'
    )
    
    granted_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='file_permissions'
    )
    
    permission_type = models.CharField(
        max_length=10,
        choices=PERMISSION_TYPES,
        default='view'
    )
    
    granted_at = models.DateTimeField(auto_now_add=True)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='granted_permissions'
    )
    
    class Meta:
        unique_together = ['file', 'granted_user']
    
    def __str__(self):
        return f"{self.file.file_name} - {self.granted_user.username} - {self.permission_type}"

