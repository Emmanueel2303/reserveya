# ReserveYa MVP

Este proyecto queda preparado para correr en local con `SQLite + API` y en despliegue con `MySQL + API`.

## Vistas principales

- `index.html`: landing y presentacion comercial
- `auth.html`: registro e inicio de sesión para negocios
- `checkout.html`: activacion del plan y cobro visual
- `dashboard.html`: panel privado con configuraci?n, facturaci?n y reservas
- `booking.html`: página pública de reservas para clientes

## Frontend dividido

- `js/app-core.js`: estado, helpers, API y funciones compartidas
- `js/auth-page.js`: flujo de acceso y registro
- `js/dashboard-page.js`: panel privado y facturaci?n
- `js/booking-page.js`: página pública de reservas
- `js/checkout-page.js`: checkout e integraci?n con Wompi
- `js/main.js`: arranque por p?gina
- `script.js`: loader legado corto

## Backend liviano

- `server.py`: servidor HTTP y API b?sica
- `db.py`: conexion de base de datos, creacion automatica de tablas y modo local con SQLite
- integraci?n Wompi por variables de entorno

## Que guarda la app

- negocio y configuraci?n general
- servicios y horarios
- estado de suscripci?n
- historial de facturas simuladas
- reservas creadas desde la página pública

## C?mo arrancarlo

### Modo local rapido

Desde `C:\PROYECTOS\RESERVEYA`:

```powershell
python -m pip install -r requirements.txt
python server.py
```

En este modo la app usa `SQLite` automaticamente y guarda los datos en `data/reserveya.db`.

Luego abre:

- `http://127.0.0.1:8000`

### Modo MySQL

Si quieres forzar MySQL, define `DB_MODE=mysql` y las variables de conexion:

```powershell
$env:DB_MODE="mysql"
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="3306"
$env:DB_NAME="reserveya"
$env:DB_USER="root"
$env:DB_PASSWORD=""
$env:SMTP_HOST="smtp.tu-proveedor.com"
$env:SMTP_PORT="587"
$env:SMTP_USER="usuario_smtp"
$env:SMTP_PASSWORD="clave_smtp"
$env:SMTP_FROM_EMAIL="noreply@tu-dominio.com"
$env:SMTP_FROM_NAME="ReserveYa"
$env:WOMPI_PUBLIC_KEY="pub_test_xxx"
$env:WOMPI_INTEGRITY_SECRET="test_integrity_xxx"
$env:WOMPI_EVENTS_SECRET="test_events_xxx"
$env:WOMPI_ENV="sandbox"
# Opcional en despliegue:
# $env:APP_BASE_URL="https://tu-dominio.com"

python -m pip install -r requirements.txt
python server.py
```

## Variables necesarias para MySQL

- `DB_HOST`: host de MySQL. En XAMPP normalmente `127.0.0.1`.
- `DB_PORT`: puerto de MySQL. En XAMPP normalmente `3306`.
- `DB_NAME`: nombre de la base. Si no existe, la app la crea autom?ticamente.
- `DB_USER`: usuario MySQL.
- `DB_PASSWORD`: clave MySQL. Si `root` no tiene clave en tu XAMPP, d?jala vac?a.

La app crea la base de datos y las tablas al iniciar `server.py`.

## Verificaci?n de cuenta

El flujo del negocio ahora es:

1. Crear cuenta
2. Verificar correo o WhatsApp
3. Elegir plan y pagar
4. Entrar al panel

### Correo

Para verificar por correo, configura:

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`
- `SMTP_FROM_NAME`
- Opcional: `SMTP_USE_TLS=true`
- Opcional: `SMTP_USE_SSL=false`

### WhatsApp

Para verificar por WhatsApp, el backend usa `Twilio Verify`. Configura:

- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_VERIFY_SERVICE_SID`

Opcionalmente puedes ajustar:

- `VERIFICATION_CODE_TTL_MINUTES`
- `VERIFICATION_RESEND_COOLDOWN_SECONDS`

## Notificaciones por WhatsApp

El panel ahora puede:

- avisar al cliente cuando su reserva se crea
- avisar cuando el negocio cambia el estado
- enviar recordatorios automáticos antes de la cita
- enviar recordatorios manuales desde el dashboard

Para activar esta parte, el backend usa `Twilio WhatsApp Messaging`. Configura:

- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_WHATSAPP_FROM`

Opcional para escenarios de plantilla aprobada:

- `TWILIO_WHATSAPP_TEMPLATE_BOOKING_CREATED`
- `TWILIO_WHATSAPP_TEMPLATE_BOOKING_UPDATED`
- `TWILIO_WHATSAPP_TEMPLATE_BOOKING_REMINDER`

Opcional para pruebas o ventana libre:

- `TWILIO_WHATSAPP_ALLOW_FREEFORM=true`
- `DEFAULT_REMINDER_LEAD_MINUTES=120`
- `BOOKING_REMINDER_POLL_SECONDS=60`

Nota:

- la cita ahora guarda fecha real para poder programar recordatorios automáticos
- el negocio puede ajustar desde el panel cu?ntos minutos antes se env?a el recordatorio
- el servidor revisa recordatorios pendientes en segundo plano

## Endpoints incluidos

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/health`
- `GET /api/business/me`
- `PUT /api/business/me`
- `POST /api/payments/wompi/prepare`
- `GET /api/payments/wompi/verify?id=...`
- `POST /api/payments/wompi/webhook`
- `POST /api/subscription/checkout`
- `GET /api/public/business?slug=...`
- `POST /api/bookings/public`
- `POST /api/bookings/manage`

## Publicaci?n

Antes de subir:

1. Configura en tu hosting `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `WOMPI_PUBLIC_KEY`, `WOMPI_INTEGRITY_SECRET`, `WOMPI_EVENTS_SECRET` y `APP_BASE_URL`.
2. En el dashboard de Wompi registra la URL de eventos apuntando a `/api/payments/wompi/webhook`.
3. Usa `sandbox` para pruebas y cambia `WOMPI_ENV` a `production` cuando pongas llaves reales.
4. Si quieres factura por correo automático, aún falta conectar un proveedor de email.
