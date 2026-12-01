import uuid

import segno
from django.conf import settings
from django.db import models
from django.utils import timezone


class Campana(models.Model):
    """Promoción de la óptica con fechas de inicio y fin (ej. "Campaña de Navidad")."""

    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, verbose_name="descripción")
    fecha_inicio = models.DateField(verbose_name="fecha de inicio")
    fecha_fin = models.DateField(verbose_name="fecha de fin")
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "campaña"
        verbose_name_plural = "campañas"

    def __str__(self):
        return self.nombre

    def esta_vigente(self):
        """Está vigente si está marcada como activa y hoy cae dentro de sus fechas."""
        hoy = timezone.localdate()  # fecha local (Madrid), no la UTC
        return self.activa and self.fecha_inicio <= hoy <= self.fecha_fin


class Beneficio(models.Model):
    """Lo que ofrece una campaña: un descuento, un regalo o un servicio."""

    TIPOS = (
        ("descuento", "Descuento"),
        ("regalo", "Regalo"),
        ("servicio", "Servicio"),
    )
    # PROTECT: no se puede borrar una campaña que ya tiene beneficios
    campana = models.ForeignKey(
        Campana, on_delete=models.PROTECT, verbose_name="campaña"
    )
    titulo = models.CharField(max_length=100, verbose_name="título")
    descripcion = models.TextField(blank=True, verbose_name="descripción")
    condiciones = models.TextField(blank=True)
    tipo = models.CharField(choices=TIPOS, max_length=20)
    # Cuántos cupones de este beneficio puede pedir cada cliente
    limite_por_cliente = models.PositiveSmallIntegerField(
        default=1, verbose_name="límite por cliente"
    )

    def __str__(self):
        return self.titulo


class Cupon(models.Model):
    """Cupón de un cliente para un beneficio. Se identifica con un código UUID
    que va dentro del QR y que el dependiente escanea en la tienda."""

    ESTADOS = (
        ("activo", "Activo"),
        ("canjeado", "Canjeado"),
        ("caducado", "Caducado"),
    )
    # CASCADE: si el cliente se da de baja, sus cupones se borran con él (RGPD)
    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # UUID en vez de un número correlativo para que nadie pueda adivinar códigos
    codigo = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name="código")
    # auto_now_add: Django pone la fecha al crear el cupón, no se edita después
    fecha_emision = models.DateTimeField(
        auto_now_add=True, verbose_name="fecha de emisión"
    )
    beneficio = models.ForeignKey(Beneficio, on_delete=models.PROTECT)
    fecha_caducidad = models.DateField(verbose_name="fecha de caducidad")
    estado = models.CharField(choices=ESTADOS, max_length=20, default="activo")

    class Meta:
        verbose_name = "cupón"
        verbose_name_plural = "cupones"

    def __str__(self):
        return f"{self.beneficio} - {self.cliente}"

    @property
    def qr(self):
        """Devuelve el QR del código como imagen SVG lista para usar en un <img>.
        Se genera al vuelo, así que no hay que guardar ningún archivo."""
        return segno.make(str(self.codigo)).svg_data_uri(scale=5)


class Canje(models.Model):
    """Registro de que un cupón se ha usado en tienda, quién lo atendió y cuándo."""

    # OneToOne: un cupón solo puede tener un canje. Si dos dependientes lo
    # escanean a la vez, la base de datos rechaza el segundo (UNIQUE).
    cupon = models.OneToOneField(Cupon, on_delete=models.CASCADE, verbose_name="cupón")
    # PROTECT: no se puede borrar a un dependiente que ya ha hecho canjes
    dependiente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    fecha_canje = models.DateTimeField(auto_now_add=True, verbose_name="fecha de canje")

    class Meta:
        verbose_name = "canje"
        verbose_name_plural = "canjes"

    def __str__(self):
        return f"{self.cupon} - {self.fecha_canje}"