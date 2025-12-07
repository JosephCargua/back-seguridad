from django.db import models
from django.conf import settings

class Documento(models.Model):
    TIPO = [
        ("OFICIO", "Oficio"),
        ("MEMORANDO", "Memorando")
    ]

    CATEGORIA = [
        ("NORMAL", "Normal"),
        ("CIFRADO", "Cifrado")
    ]

    ESTADO = [
        ("ELABORACION", "En elaboración"),
        ("ENVIADO", "Enviado"),
        ("RECIBIDO", "Recibido"),
        ("NO_ENVIADO", "No enviado"),
        ("BORRADOR", "Borrador")
    ]

    titulo = models.CharField(max_length=200)
    contenido = models.TextField()
    tipo = models.CharField(max_length=10, choices=TIPO)
    categoria = models.CharField(max_length=10, choices=CATEGORIA)
    
    archivo_pdf = models.FileField(upload_to="pdfs/", null=True, blank=True)
    firmado_qr = models.ImageField(upload_to="qr/", null=True, blank=True)
    documentos_adjuntos = models.ManyToManyField('self', blank=True, symmetrical=False, related_name='documento_principal')
    clave_cifrado = models.CharField(max_length=100, null=True, blank=True)

    estado = models.CharField(max_length=20, choices=ESTADO, default="BORRADOR")
    es_borrador = models.BooleanField(default=True)
    
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documentos_creados')
    destinatarios = models.ManyToManyField(settings.AUTH_USER_MODEL, through='PermisoDocumento', related_name="documentos_recibidos")

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)
    fecha_envio = models.DateTimeField(null=True, blank=True)

    def get_masked_titulo(self):
        if len(self.titulo) > 10:
            return self.titulo[:5] + '***' + self.titulo[-5:]
        return '***'

    def get_masked_contenido(self):
        if len(self.contenido) > 20:
            return self.contenido[:10] + '***' + self.contenido[-10:]
        return '***'

    def __str__(self):
        return f"{self.tipo} - {self.titulo}"


class PermisoDocumento(models.Model):
    PERMISOS = [
        ("LECTURA", "Lectura"),
        ("ESCRITURA", "Escritura"),
        ("LECTURA_ESCRITURA", "Lectura y Escritura")
    ]

    documento = models.ForeignKey(Documento, on_delete=models.CASCADE)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    permiso = models.CharField(max_length=20, choices=PERMISOS, default="LECTURA")
    fecha_asignacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['documento', 'usuario']

    def __str__(self):
        return f"{self.usuario.username} - {self.documento.titulo} - {self.permiso}"
