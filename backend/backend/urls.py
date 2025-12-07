"""
URL configuration for backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from authentication.views import RegisterView
from usuarios.views import UserProfileView

def api_root(request):
    return JsonResponse({
        'message': 'API Backend - Sistema de Gestión de Documentos',
        'version': '1.0',
        'endpoints': {
            'admin': '/admin/',
            'auth': '/auth/',
            'api_usuarios': '/api/usuarios/',
            'api_documentos': '/api/documentos/',
            'files': '/files/',
            'audit': '/audit/',
            'pdf': '/pdf/',
        }
    })

urlpatterns = [
    path('', api_root, name='api-root'),
    path('admin/', admin.site.urls),
    path('auth/', include('authentication.urls')),
    path('register', RegisterView.as_view(), name='register'),
    path('users/profile', UserProfileView.as_view(), name='user-profile'),
    path('api/usuarios/', include('usuarios.urls')),
    path('api/documentos/', include('documentos.urls')),
    path('files/', include('files.urls')),
    path('audit/', include('audit.urls')),
    path('pdf/', include('seguridad.pdf.urls')),
    path('social-auth/', include('social_django.urls', namespace='social')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
