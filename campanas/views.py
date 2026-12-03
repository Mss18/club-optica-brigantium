import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Beneficio, Campana, Canje, Cupon

# Logger propio para los canjes: escribe en logs/canjes.log (ver LOGGING en settings)
logger = logging.getLogger("canjes")


def inicio(request):
    """Portada pública: muestra solo las campañas activas y dentro de fechas."""
    hoy = timezone.localdate()
    campanas = Campana.objects.filter(
        activa=True,
        fecha_inicio__lte=hoy,
        fecha_fin__gte=hoy,
    )
    return render(request, "campanas/inicio.html", {"campanas": campanas})


@login_required
# Pedir un cupón cambia datos, así que solo se acepta por POST (con CSRF)
@require_POST
def pedir_cupon(request, beneficio_id):
    """Crea un cupón para el cliente logueado si cumple las condiciones."""
    # Las comprobaciones se hacen aquí, en el servidor: ocultar el botón en la
    # plantilla no basta, cualquiera podría lanzar la petición a mano.
    if not request.user.es_cliente():
        messages.error(request, "Solo los clientes pueden pedir cupones")
        return redirect("inicio")
    beneficio = get_object_or_404(Beneficio, id=beneficio_id)
    if not beneficio.campana.esta_vigente():
        messages.error(request, "Esta campaña no está disponible")
        return redirect("inicio")
    # Cupones que ya tiene este cliente de este beneficio, para aplicar el límite
    ya_tiene = Cupon.objects.filter(cliente=request.user, beneficio=beneficio).count()
    if ya_tiene < beneficio.limite_por_cliente:
        # El cupón caduca cuando termina la campaña
        Cupon.objects.create(
            cliente=request.user,
            beneficio=beneficio,
            fecha_caducidad=beneficio.campana.fecha_fin,
        )
        messages.success(request, "Cupón añadido a tu cuenta")
    else:
        messages.error(request, "Ya tienes el máximo de cupones de este beneficio")
    # Se redirige siempre tras el POST (patrón PRG) para que al recargar la
    # página no se repita la petición
    return redirect("mis_cupones")


@login_required
def mis_cupones(request):
    """Lista los cupones del cliente logueado, los más recientes primero."""
    # Se filtra por request.user: un cliente nunca ve cupones de otro
    cupones = Cupon.objects.filter(cliente=request.user).order_by("-fecha_emision")
    return render(request, "campanas/mis_cupones.html", {"cupones": cupones})


def es_dependiente(usuario):
    """Dice si el usuario pertenece al grupo Dependiente (se usa como permiso)."""
    return usuario.groups.filter(name="Dependiente").exists()


def es_administrador(usuario):
    """Administrador = superusuario o miembro del grupo Administrador."""
    return (
        usuario.is_superuser
        or usuario.groups.filter(name="Administrador").exists()
    )


@login_required
@user_passes_test(es_dependiente)  # solo el personal de la tienda puede canjear
def canjear(request):
    """Pantalla del dependiente: recibe el código del QR (o escrito a mano) y
    canjea el cupón si sigue siendo válido. Todo se decide en el servidor."""
    if request.method == "POST":
        codigo = request.POST.get("codigo", "").strip()
        try:
            # Todo el canje va en una transacción: o se hace entero o no se hace nada
            with transaction.atomic():
                # select_for_update bloquea la fila del cupón hasta terminar, así
                # que dos dependientes que lo escaneen a la vez no pasan a la vez
                cupon = Cupon.objects.select_for_update().get(codigo=codigo)
                if cupon.estado != "activo":
                    messages.error(request, "Este cupón ya no está activo")
                    logger.warning(
                        "RECHAZADO codigo=%r motivo=no_activo dependiente=%s",
                        codigo,
                        request.user.username,
                    )
                # La caducidad se vuelve a comprobar aquí: el estado guardado
                # puede seguir en "activo" aunque la fecha ya haya pasado
                elif cupon.fecha_caducidad < timezone.localdate():
                    messages.error(request, "Este cupón ha caducado")
                    logger.warning(
                        "RECHAZADO codigo=%r motivo=caducado dependiente=%s",
                        codigo,
                        request.user.username,
                    )
                else:
                    Canje.objects.create(cupon=cupon, dependiente=request.user)
                    cupon.estado = "canjeado"
                    cupon.save()
                    # El log de éxito se escribe solo si la transacción llega a
                    # confirmarse; así no queda registrado un canje que se deshizo
                    transaction.on_commit(
                        lambda: logger.info(
                            "CANJE cupon=%s dependiente=%s",
                            cupon.codigo,
                            request.user.username,
                        )
                    )
                    messages.success(request, f"Cupón canjeado: {cupon.beneficio}")
        # Un texto que no es un UUID válido lanza ValidationError al consultar
        except (Cupon.DoesNotExist, ValidationError):
            messages.error(request, "El código no existe")
            # %r muestra el texto entre comillas y con los caracteres raros
            # escapados, para que nadie pueda inyectar líneas falsas en el log
            logger.warning(
                "RECHAZADO codigo=%r motivo=codigo_inexistente dependiente=%s",
                codigo,
                request.user.username,
            )
        # Última barrera: el OneToOne de Canje impide dos canjes del mismo cupón
        except IntegrityError:
            messages.error(request, "Este cupón ya no está activo")
            logger.warning(
                "RECHAZADO codigo=%r motivo=doble_canje dependiente=%s",
                codigo,
                request.user.username,
            )
    return render(request, "campanas/canjear.html")


@login_required
@user_passes_test(es_administrador)  # el permiso se comprueba en el servidor
def metricas(request):
    """Estadísticas del club para el administrador (dos gráficos)."""
    # GROUP BY en la base de datos: una fila por estado / por beneficio
    por_estado = Cupon.objects.values("estado").annotate(total=Count("id"))
    por_beneficio = (
        Cupon.objects.values("beneficio__titulo")
        .annotate(total=Count("id"))
        .order_by("-total")
    )
    nombres_estado = dict(Cupon.ESTADOS)  # {"activo": "Activo", ...}
    contexto = {
        "estados": {
            "etiquetas": [nombres_estado[f["estado"]] for f in por_estado],
            "valores": [f["total"] for f in por_estado],
        },
        "beneficios": {
            "etiquetas": [f["beneficio__titulo"] for f in por_beneficio],
            "valores": [f["total"] for f in por_beneficio],
        },
    }
    return render(request, "campanas/metricas.html", contexto)