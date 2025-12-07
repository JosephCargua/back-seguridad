from django.db import models

class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    correo = models.EmailField()
    telefono = models.CharField(max_length=15)

    def get_masked_email(self):
        local, domain = self.correo.split('@')
        masked_local = local[:3] + '***'  # Enmascarar la parte local
        return f"{masked_local}@{domain}"

    def get_masked_telefono(self):
        return f"***-***-{self.telefono[-4:]}"  # Solo mostrar los últimos 4 dígitos
