from getpass import getpass

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand

from cuentas.models import Usuario

ROLES = ["Cliente", "Dependiente", "Administrador"]


class Command(BaseCommand):
    """Autoinstalador: deja la aplicación lista con un solo comando
    (`python manage.py instalar`). Se puede ejecutar varias veces sin
    duplicar nada."""

    help = "Instalar y configurar la BD"

    def crear_base_datos(self):
        """Crea la base de datos si no existe. SQLite crea su archivo sola, así
        que solo se hace con MySQL."""
        bd = settings.DATABASES["default"]
        if "sqlite" in bd["ENGINE"]:
            return
        # El import va aquí dentro para no exigir mysqlclient cuando se usa SQLite
        import MySQLdb

        # Se conecta sin indicar base de datos, porque todavía puede no existir
        conexion = MySQLdb.connect(
            host=bd["HOST"],
            user=bd["USER"],
            passwd=bd["PASSWORD"],
            port=int(bd["PORT"]),
        )
        cursor = conexion.cursor()
        # IF NOT EXISTS: si ya estaba creada, no da error. utf8mb4 admite tildes y emojis.
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{bd['NAME']}` CHARACTER SET utf8mb4"
        )
        conexion.close()

    def handle(self, *args, **options):
        self.stdout.write("Iniciando la autoinstalación de la BD")
        self.crear_base_datos()
        # Crea las tablas aplicando las migraciones
        call_command("migrate")

        # get_or_create: crea el rol solo si no existía (por eso se puede repetir)
        for rol in ROLES:
            _, creado = Group.objects.get_or_create(name=rol)
            if creado:
                self.stdout.write(f"Rol {rol} creado correctamente")
            else:
                self.stdout.write(f"El rol {rol} ya existía")

        if Usuario.objects.filter(is_superuser=True).exists():
            self.stdout.write("Ya existe un superusuario")
        else:
            nombre_usuario = input("Nombre de usuario: ")

            if Usuario.objects.filter(username=nombre_usuario).exists():
                self.stdout.write(
                    f"El usuario {nombre_usuario} ya había sido registrado anteriormente"
                )
            else:
                correo = input("Indica un correo: ")
                # getpass no muestra lo que se escribe y la clave no queda en el código
                clave = getpass("Contraseña: ")

                # create_superuser guarda la contraseña cifrada
                administrador = Usuario.objects.create_superuser(
                    username=nombre_usuario, email=correo, password=clave
                )
                administrador.groups.add(Group.objects.get(name="Administrador"))
                self.stdout.write(
                    f"Administrador {nombre_usuario} creado correctamente"
                )

        self.stdout.write("Autoinstalación de la BD completada")