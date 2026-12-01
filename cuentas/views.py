from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from cuentas.forms import RegistroForm


def registro(request):
    """Alta de un cliente nuevo. Si el formulario es válido se crea el usuario,
    se mete en el grupo Cliente y se le manda al login."""
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            # El rol se asigna en el servidor: quien se registra siempre es
            # Cliente. Dependiente y Administrador solo los da el administrador.
            # (El grupo lo crea el comando `instalar`.)
            usuario.groups.add(Group.objects.get(name="Cliente"))
            return redirect("login")
    else:
        form = RegistroForm()
    return render(request, "cuentas/registro.html", {"form": form})


def privacidad(request):
    """Página estática con la política de privacidad y de cookies."""
    return render(request, "cuentas/privacidad.html")


@login_required
def baja(request):
    """Derecho de supresión (RGPD): el cliente elimina su cuenta y sus datos."""
    if not request.user.es_cliente():
        messages.error(request, "Solo los clientes pueden darse de baja")
        return redirect("inicio")
    if request.method == "POST":
        # Se guarda el usuario antes de cerrar sesión, porque después
        # request.user ya no apunta a él
        usuario = request.user
        logout(request)
        # Borrado real; sus cupones se borran en cascada (on_delete=CASCADE)
        usuario.delete()
        messages.success(request, "Tu cuenta y tus datos se han eliminado")
        return redirect("inicio")
    # En GET solo se muestra el aviso de confirmación. Borrar es una acción
    # que cambia datos, así que únicamente se hace por POST.
    return render(request, "cuentas/baja.html")


@require_POST
def aceptar_cookies(request):
    """Guarda en una cookie que el usuario ya vio el aviso."""
    respuesta = redirect("inicio")
    # Cookie de un año. SameSite=Lax evita que se envíe desde webs de terceros.
    respuesta.set_cookie(
        "aviso_cookies", "1", max_age=60 * 60 * 24 * 365, samesite="Lax"
    )
    return respuesta