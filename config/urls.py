"""Rutas principales del proyecto.

Las vistas de la tienda (campañas, cupones, canje, métricas) se enlazan aquí;
las de usuarios (registro, login, baja...) viven en cuentas/urls.py.
"""

from django.contrib import admin
from django.urls import include, path

from campanas import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("", views.inicio, name="inicio"),
    path("cupon/pedir/<int:beneficio_id>/", views.pedir_cupon, name="pedir_cupon"),
    path("mis-cupones/", views.mis_cupones, name="mis_cupones"),
    path("canjear/", views.canjear, name="canjear"),
    path("metricas/", views.metricas, name="metricas"),
]