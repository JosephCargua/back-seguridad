from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CrearUsuarioViewSet, UsuarioViewSet

router = DefaultRouter()
router.register(r'usuarios', CrearUsuarioViewSet, basename='usuario')
router.register(r'perfiles', UsuarioViewSet, basename='perfil')

urlpatterns = [
    path('', include(router.urls)),
]