from rest_framework import serializers
from .models import File, FilePermission
from django.contrib.auth.models import User


class FileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = File
        fields = [
            'id', 'file_name', 'file_path', 'file_hash', 'signature',
            'pdf_password', 'user_id', 'user_email', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class FileListSerializer(serializers.ModelSerializer):
    file_id = serializers.IntegerField(source='id', read_only=True)
    access_type = serializers.SerializerMethodField()
    can_view = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()
    permission_type = serializers.SerializerMethodField()
    
    class Meta:
        model = File
        fields = [
            'file_id', 'file_name', 'access_type', 'can_view',
            'can_download', 'permission_type', 'created_at'
        ]
    
    def get_access_type(self, obj):
        request = self.context.get('request')
        if request and request.user == obj.user:
            return 'own'
        return 'shared'
    
    def get_can_view(self, obj):
        request = self.context.get('request')
        if not request:
            return False
        if request.user == obj.user:
            return True
        permission = FilePermission.objects.filter(
            file=obj, granted_user=request.user
        ).first()
        if permission:
            return permission.permission_type in ['view', 'both']
        return False
    
    def get_can_download(self, obj):
        request = self.context.get('request')
        if not request:
            return False
        if request.user == obj.user:
            return True
        permission = FilePermission.objects.filter(
            file=obj, granted_user=request.user
        ).first()
        if permission:
            return permission.permission_type in ['download', 'both']
        return False
    
    def get_permission_type(self, obj):
        request = self.context.get('request')
        if not request:
            return 'none'
        if request.user == obj.user:
            return 'full'
        permission = FilePermission.objects.filter(
            file=obj, granted_user=request.user
        ).first()
        return permission.permission_type if permission else 'none'


class FilePermissionSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='granted_user.id', read_only=True)
    email = serializers.CharField(source='granted_user.email', read_only=True)
    first_name = serializers.CharField(source='granted_user.first_name', read_only=True)
    last_name = serializers.CharField(source='granted_user.last_name', read_only=True)
    
    class Meta:
        model = FilePermission
        fields = [
            'id', 'file', 'user_id', 'email', 'first_name', 'last_name',
            'permission_type', 'granted_at'
        ]
        read_only_fields = ['id', 'granted_at']

