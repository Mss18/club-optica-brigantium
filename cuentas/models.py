from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Usuario de la web. Se amplía AbstractUser (en vez de crear un modelo
    aparte) para aprovechar el login, las contraseñas con hash y los grupos de
    Django. El rol (Cliente, Dependiente, Administrador) va en los grupos."""

    telefono = models.CharField(max_length=15, blank=True)
    fecha_nacimiento = models.DateField(blank=True, null=True)
    # El correo es único: sirve para no duplicar cuentas
    email = models.EmailField(unique=True, verbose_name="correo electrónico")
    # Cuándo aceptó la política de privacidad; queda como prueba del consentimiento
    fecha_privacidad_aceptada = models.DateTimeField(
        "privacidad aceptada el", null=True, blank=True
    )

    def es_cliente(self):
        """True si el usuario está en el grupo Cliente."""
        return self.groups.filter(name="Cliente").exists()