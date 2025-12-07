from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FileViewSet

router = DefaultRouter()
router.register(r'', FileViewSet, basename='file')

urlpatterns = [
    path('', include(router.urls)),
    path('verify-signature', FileViewSet.as_view({'post': 'verify_signature'}), name='verify-signature'),
]

