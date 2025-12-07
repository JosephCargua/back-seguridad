from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CrearDocumento

router = DefaultRouter()
router.register(r'documentos', CrearDocumento, basename='documento')

urlpatterns = [
    path('', include(router.urls)),
]
