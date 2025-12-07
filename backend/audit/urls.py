from django.urls import path
from .views import (
    FileActionsView,
    UserPermissionsView,
    UserSessionsView,
    UserFilesView,
    LoginAttemptsView,
    UserDownloadsView
)

urlpatterns = [
    path('file-actions', FileActionsView.as_view(), name='file-actions'),
    path('permissions', UserPermissionsView.as_view(), name='permissions'),
    path('sessions', UserSessionsView.as_view(), name='sessions'),
    path('files', UserFilesView.as_view(), name='files'),
    path('logins', LoginAttemptsView.as_view(), name='logins'),
    path('downloads', UserDownloadsView.as_view(), name='downloads'),
]

