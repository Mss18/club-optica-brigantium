# Club Óptica Brigantium

Plataforma web de club de clientes para una óptica independiente (Betanzos, A Coruña). Proyecto final del ciclo DAW.

## Funcionalidades
- Registro con aceptación de la política de privacidad, login/logout y baja voluntaria (borrado de datos).
- Campañas y beneficios gestionados desde el panel de administración.
- Cupones con QR (UUID, sin datos personales) y límite por cliente.
- Canje en tienda con cámara o código manual; transacción atómica y log en `logs/canjes.log`.
- Roles (Cliente, Dependiente, Administrador) comprobados en el servidor.
- Métricas con gráficos (Chart.js) para el administrador.
- Aviso de cookies, política de privacidad y envío de cupones por correo (modo consola por defecto).

## Tecnologías
Python 3.13, Django 5.2, MySQL 8 (local) / SQLite (PythonAnywhere gratuito), Bootstrap 5, html5-qrcode, Chart.js, segno.

## Puesta en marcha local
1. `git clone https://github.com/Mss18/club-optica-brigantium` y crear un entorno virtual.
2. `pip install -r requirements.txt`
3. Copiar `config/local_settings.example.py` a `config/local_settings.py` y poner los datos de MySQL.
4. `python manage.py instalar` (crea BD, tablas, roles y administrador).
5. `python manage.py runserver`

## Demo
https://maserantos.pythonanywhere.com

## Pruebas
Plan de pruebas manual (30 casos) en el Anexo A de la memoria.

## Notas
- La interfaz es adaptable a móvil (menú con hamburguesa).
- El envío de correo desde el panel usa por defecto el backend de consola de Django (modo prueba). Para enviar de verdad hay que configurar SMTP en `config/local_settings.py`.
