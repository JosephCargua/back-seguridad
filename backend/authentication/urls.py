from django.urls import path
from .views import (
    microsoft_login, microsoft_callback, ProtectedView,
    TwoFactorRequestView, TwoFactorLogoutView, RegisterView,
    AdminUsersView, AdminUpdateUserView
)
from . import views
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('login/', views.microsoft_login, name='microsoft_login'),
    path('callback/', views.microsoft_callback, name='microsoft_callback'),
    path('protected/', ProtectedView.as_view(), name='protected_view'),
    path('two-factor/request-2fa', TwoFactorRequestView.as_view(), name='two-factor-request'),
    path('two-factor/logout', TwoFactorLogoutView.as_view(), name='two-factor-logout'),
    path('admin/users', views.AdminUsersView.as_view(), name='admin-users'),
    path('admin/update-user', views.AdminUpdateUserView.as_view(), name='admin-update-user'),
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
