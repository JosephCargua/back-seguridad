from django.urls import path
from .views import PdfEncryptView, ProtectDownloadPdfView

urlpatterns = [
    path('encrypt-pdf/', PdfEncryptView.as_view(), name='encrypt_pdf'),
    path('protect-dw-pdf', ProtectDownloadPdfView.as_view(), name='protect_dw_pdf'),
]
