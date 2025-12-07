from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Usuario


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UsuarioSerializer(serializers.ModelSerializer):
    email_masked = serializers.SerializerMethodField()
    telefono_masked = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = ['id', 'nombre', 'correo', 'email_masked', 'telefono', 'telefono_masked']

    def get_email_masked(self, obj):
        return obj.get_masked_email()

    def get_telefono_masked(self, obj):
        return obj.get_masked_telefono()
