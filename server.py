from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import smtplib
import ssl
import threading
import time
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from email.message import EmailMessage
from hashlib import pbkdf2_hmac
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request
from urllib.parse import parse_qs, quote, urlencode, urlparse
from zoneinfo import ZoneInfo

from db import DatabaseIntegrityError, connection_summary, db_mode, get_db, init_db

ROOT_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8000
APP_BASE_URL = os.getenv("APP_BASE_URL", "").strip().rstrip("/")
APP_TIMEZONE = os.getenv("APP_TIMEZONE", "America/Bogota").strip() or "America/Bogota"
WOMPI_PUBLIC_KEY = os.getenv("WOMPI_PUBLIC_KEY", "").strip()
WOMPI_INTEGRITY_SECRET = os.getenv("WOMPI_INTEGRITY_SECRET", "").strip()
WOMPI_EVENTS_SECRET = os.getenv("WOMPI_EVENTS_SECRET", "").strip()
WOMPI_ENV = os.getenv("WOMPI_ENV", "").strip().lower()
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587").strip() or "587")
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "").strip()
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "ReserveYa").strip() or "ReserveYa"
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").strip().lower() not in {"0", "false", "no"}
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes"}
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
TWILIO_VERIFY_SERVICE_SID = os.getenv("TWILIO_VERIFY_SERVICE_SID", "").strip()
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "").strip()
TWILIO_WHATSAPP_ALLOW_FREEFORM = os.getenv("TWILIO_WHATSAPP_ALLOW_FREEFORM", "true").strip().lower() not in {
    "0",
    "false",
    "no",
}
TWILIO_WHATSAPP_TEMPLATE_BOOKING_CREATED = os.getenv("TWILIO_WHATSAPP_TEMPLATE_BOOKING_CREATED", "").strip()
TWILIO_WHATSAPP_TEMPLATE_BOOKING_UPDATED = os.getenv("TWILIO_WHATSAPP_TEMPLATE_BOOKING_UPDATED", "").strip()
TWILIO_WHATSAPP_TEMPLATE_BOOKING_REMINDER = os.getenv("TWILIO_WHATSAPP_TEMPLATE_BOOKING_REMINDER", "").strip()
VERIFICATION_CODE_TTL_MINUTES = int(os.getenv("VERIFICATION_CODE_TTL_MINUTES", "10").strip() or "10")
VERIFICATION_RESEND_COOLDOWN_SECONDS = int(
    os.getenv("VERIFICATION_RESEND_COOLDOWN_SECONDS", "45").strip() or "45"
)
DEFAULT_REMINDER_LEAD_MINUTES = int(os.getenv("DEFAULT_REMINDER_LEAD_MINUTES", "120").strip() or "120")
BOOKING_REMINDER_POLL_SECONDS = int(os.getenv("BOOKING_REMINDER_POLL_SECONDS", "60").strip() or "60")
TWILIO_VERIFY_BASE_URL = "https://verify.twilio.com/v2"
try:
    APP_TZ = ZoneInfo(APP_TIMEZONE)
except Exception:  # pragma: no cover - depende del entorno local
    APP_TZ = timezone(timedelta(hours=-5))

PLAN_CATALOG = {
    "monthly": {
        "id": "monthly",
        "name": "Plan mensual",
        "shortName": "Mensual",
        "amount": 29900,
        "cycle": "1 mes",
        "display": "COP $29.900 / mes",
        "compareAt": 0,
        "days": 30,
        "promoLabel": "Entrada flexible",
    },
    "semiannual": {
        "id": "semiannual",
        "name": "Plan semestral",
        "shortName": "6 meses",
        "amount": 149900,
        "cycle": "6 meses",
        "display": "COP $149.900 / 6 meses",
        "compareAt": 179400,
        "days": 182,
        "promoLabel": "Ahorra COP $29.500 por tiempo limitado",
    },
    "annual": {
        "id": "annual",
        "name": "Plan anual",
        "shortName": "Anual",
        "amount": 299900,
        "cycle": "12 meses",
        "display": "COP $299.900 / año",
        "compareAt": 358800,
        "days": 365,
        "promoLabel": "Ahorra COP $58.900 en lanzamiento",
    },
}

DEFAULT_STATE = {
    "businessName": "Tu negocio",
    "ownerName": "Propietario",
    "ownerEmail": "hola@tunegocio.com",
    "category": "Categoría de tu negocio",
    "city": "Tu ciudad",
    "address": "Dirección principal",
    "whatsapp": "+57 300 000 0000",
    "coverTag": "Negocio activo",
    "coverImage": "",
    "about": "Presenta tus servicios, horarios y forma de atender desde una página clara y profesional.",
    "publicHeadline": "Reservas simples y organizadas para tus clientes",
    "publicSubheadline": "Comparte tu link, recibe citas sin login y manten una experiencia limpia para el cliente.",
    "bookingPanelLabel": "Reserva tu cita",
    "confirmationNote": "Tu solicitud qued? registrada y el negocio te confirmar? por WhatsApp.",
    "supportMessage": "Atención directa por WhatsApp para cambios o dudas.",
    "publicSlug": "tu-negocio",
    "settings": {
        "optionalEmail": True,
        "allowHomeService": True,
        "notifyBookingCreatedWhatsapp": False,
        "notifyBookingUpdatesWhatsapp": False,
        "notifyBookingRemindersWhatsapp": False,
        "reminderLeadMinutes": DEFAULT_REMINDER_LEAD_MINUTES,
    },
    "verification": {
        "status": "pending",
        "method": "email",
        "methodLabel": "Correo",
        "maskedDestination": "",
        "verifiedAt": "",
        "expiresAt": "",
        "resendAvailableAt": "",
        "availableMethods": [],
    },
    "billing": {
        "selectedPlan": "monthly",
        "status": "pending",
        "method": "",
        "payerName": "",
        "payerEmail": "",
        "invoiceNumber": "",
        "invoiceSentTo": "",
        "lastPaymentDate": "",
        "lastAmount": 29900,
        "nextBillingDate": "",
        "promoLabel": "Entrada flexible",
    },
    "schedule": [
        {"day": "Lunes", "open": True, "from": "09:00", "to": "19:00"},
        {"day": "Martes", "open": True, "from": "09:00", "to": "19:00"},
        {"day": "Miércoles", "open": True, "from": "09:00", "to": "19:00"},
        {"day": "Jueves", "open": True, "from": "09:00", "to": "19:00"},
        {"day": "Viernes", "open": True, "from": "09:00", "to": "20:00"},
        {"day": "Sábado", "open": True, "from": "09:00", "to": "18:00"},
        {"day": "Domingo", "open": False, "from": "10:00", "to": "14:00"},
    ],
    "services": [
        {
            "name": "Servicio principal",
            "price": "$48.000",
            "duration": "50 min",
            "badge": "Destacado",
            "mode": "local",
            "image": "",
            "description": "Servicio recomendado para quienes quieren una experiencia completa.",
        },
        {
            "name": "Servicio express",
            "price": "$32.000",
            "duration": "35 min",
            "badge": "Alta demanda",
            "mode": "local",
            "image": "",
            "description": "Ideal para clientes que necesitan una cita agil y bien presentada.",
        },
        {
            "name": "Servicio a domicilio",
            "price": "$90.000",
            "duration": "90 min",
            "badge": "A domicilio",
            "mode": "domicilio",
            "image": "",
            "description": "Reserva una visita en casa para zonas cercanas y horarios definidos.",
        },
    ],
    "portfolio": [
        {"title": "Antes y despues", "image": ""},
        {"title": "Detalle del servicio", "image": ""},
        {"title": "Espacio del negocio", "image": ""},
        {"title": "Resultado final", "image": ""},
    ],
    "team": [
        {"name": "", "role": "", "bio": "", "image": ""},
        {"name": "", "role": "", "bio": "", "image": ""},
        {"name": "", "role": "", "bio": "", "image": ""},
    ],
    "reviews": [
        {
            "name": "",
            "city": "",
            "rating": 5,
            "content": "",
            "dateLabel": "",
            "avatar": "",
            "photo": "",
        },
        {
            "name": "",
            "city": "",
            "rating": 5,
            "content": "",
            "dateLabel": "",
            "avatar": "",
            "photo": "",
        },
        {
            "name": "",
            "city": "",
            "rating": 5,
            "content": "",
            "dateLabel": "",
            "avatar": "",
            "photo": "",
        },
    ],
}


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def utc_now_dt() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def parse_iso_datetime(value: Any) -> datetime | None:
    raw_value = str(value or "").strip()
    if not raw_value:
        return None
    try:
        parsed = datetime.fromisoformat(raw_value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).replace(microsecond=0)


def normalize_reminder_lead_minutes(value: Any) -> int:
    try:
        minutes = int(value)
    except (TypeError, ValueError):
        minutes = DEFAULT_REMINDER_LEAD_MINUTES
    return min(1440, max(15, minutes))


def normalize_day_name(value: Any) -> str:
    text = (
        str(value or "")
        .strip()
        .lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
    )
    for candidate in ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"):
        if candidate in text:
            return candidate
    return ""


def build_public_day_label(appointment_local: datetime) -> str:
    weekday_labels = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    month_labels = [
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ]
    return f"{weekday_labels[appointment_local.weekday()]} {appointment_local.day} de {month_labels[appointment_local.month - 1]}"


def build_appointment_local_datetime(appointment_date: str, slot_label: str) -> datetime | None:
    date_value = str(appointment_date or "").strip()
    slot_value = str(slot_label or "").strip()
    if not date_value or not slot_value:
        return None

    try:
        appointment_day = datetime.strptime(date_value, "%Y-%m-%d").date()
        hours, minutes = slot_value.split(":", 1)
        appointment_time = datetime.strptime(f"{hours}:{minutes}", "%H:%M").time()
    except ValueError:
        return None

    return datetime.combine(appointment_day, appointment_time, tzinfo=APP_TZ).replace(microsecond=0)


def fallback_appointment_local_datetime(day_label: str, slot_label: str) -> datetime | None:
    normalized_day = normalize_day_name(day_label)
    if not normalized_day:
        return None

    weekday_index = {
        "lunes": 0,
        "martes": 1,
        "miercoles": 2,
        "jueves": 3,
        "viernes": 4,
        "sabado": 5,
        "domingo": 6,
    }[normalized_day]
    now_local = datetime.now(APP_TZ).replace(microsecond=0)
    fallback_candidate = build_appointment_local_datetime(now_local.date().isoformat(), slot_label)
    if fallback_candidate is None:
        return None

    days_ahead = (weekday_index - now_local.weekday()) % 7
    candidate = fallback_candidate + timedelta(days=days_ahead)
    if candidate <= now_local:
        candidate += timedelta(days=7)
    return candidate


def compute_booking_schedule_fields(payload: dict[str, Any], business: dict[str, Any]) -> dict[str, str]:
    day_label = str(payload.get("dayLabel") or "").strip()
    slot_label = str(payload.get("slotLabel") or "").strip()
    appointment_date = str(payload.get("appointmentDate") or "").strip()

    appointment_local = build_appointment_local_datetime(appointment_date, slot_label)
    if appointment_local is None:
        appointment_local = fallback_appointment_local_datetime(day_label, slot_label)

    if appointment_local is None:
        return {
            "day_label": day_label,
            "appointment_date": appointment_date,
            "appointment_at": "",
            "reminder_due_at": "",
        }

    reminder_lead_minutes = normalize_reminder_lead_minutes(business.get("reminder_lead_minutes"))
    appointment_utc = appointment_local.astimezone(UTC).replace(microsecond=0)
    reminder_due_utc = max(
        utc_now_dt(),
        (appointment_local - timedelta(minutes=reminder_lead_minutes)).astimezone(UTC).replace(microsecond=0),
    )
    return {
        "day_label": day_label or build_public_day_label(appointment_local),
        "appointment_date": appointment_local.date().isoformat(),
        "appointment_at": appointment_utc.isoformat(),
        "reminder_due_at": reminder_due_utc.isoformat(),
    }


def get_plan(plan_id: str | None) -> dict[str, Any]:
    return PLAN_CATALOG.get(plan_id or "", PLAN_CATALOG["monthly"])


def smtp_is_configured() -> bool:
    return bool(SMTP_HOST and SMTP_FROM_EMAIL)


def whatsapp_is_configured() -> bool:
    return bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_VERIFY_SERVICE_SID)


def whatsapp_messaging_is_configured() -> bool:
    return bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_WHATSAPP_FROM)


def verification_channels() -> dict[str, bool]:
    return {
        "email": smtp_is_configured(),
        "whatsapp": False,
    }


def available_verification_methods() -> list[dict[str, str]]:
    channels = verification_channels()
    methods: list[dict[str, str]] = []
    if channels["email"]:
        methods.append({"id": "email", "label": "Correo"})
    return methods


def booking_status_label(status: str) -> str:
    normalized = str(status or "").strip().lower()
    if normalized == "confirmed":
        return "confirmada"
    if normalized == "cancelled":
        return "cancelada"
    return "pendiente"


def normalize_verification_method(value: str | None) -> str:
    return "email"


def verification_method_label(method: str) -> str:
    return "WhatsApp" if method == "whatsapp" else "Correo"


def mask_email(value: str) -> str:
    email = str(value or "").strip()
    if "@" not in email:
        return email
    username, domain = email.split("@", 1)
    if len(username) <= 2:
        masked_user = username[:1] + "*"
    else:
        masked_user = username[:2] + "*" * max(1, len(username) - 2)
    return f"{masked_user}@{domain}"


def format_whatsapp_e164(value: str) -> str:
    prefix, phone = sanitize_phone_number(value)
    digits = "".join(char for char in phone if char.isdigit())
    if prefix == "+57" and len(digits) == 10:
        return f"+57{digits}"
    if digits:
        return f"{prefix}{digits}"
    return ""


def format_whatsapp_destination(value: str) -> str:
    phone = format_whatsapp_e164(value)
    return f"whatsapp:{phone}" if phone else ""


def mask_phone(value: str) -> str:
    digits = "".join(char for char in str(value or "") if char.isdigit())
    if len(digits) <= 4:
        return value
    return f"+{digits[:2]} *** *** {digits[-4:]}"


def verification_destination_mask(method: str, business: dict[str, Any]) -> str:
    if method == "whatsapp":
        return mask_phone(str(business.get("whatsapp") or ""))
    return mask_email(str(business.get("email") or ""))


def truncate_preview(message: str, limit: int = 280) -> str:
    text = str(message or "").strip()
    return text[: limit - 1] + "…" if len(text) > limit else text


def verification_expires_at() -> str:
    return (datetime.now(UTC) + timedelta(minutes=VERIFICATION_CODE_TTL_MINUTES)).replace(microsecond=0).isoformat()


def verification_resend_available_at(created_at: str) -> str:
    base = parse_datetime(created_at) or datetime.now(UTC)
    return (base + timedelta(seconds=VERIFICATION_RESEND_COOLDOWN_SECONDS)).replace(microsecond=0).isoformat()


def generate_verification_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def build_verification_subject(business_name: str) -> str:
    return f"Verifica tu cuenta de ReserveYa para {business_name}"


def build_verification_message(business_name: str, code: str) -> str:
    return (
        f"Tu codigo de verificacion para ReserveYa es {code}. "
        f"Este codigo vence en {VERIFICATION_CODE_TTL_MINUTES} minutos. "
        f"Si no iniciaste este registro para {business_name}, ignora este mensaje."
    )


def send_email_verification(destination: str, business_name: str, code: str) -> None:
    if not smtp_is_configured():
        raise ValueError("La verificacion por correo requiere configurar SMTP en el servidor.")

    message = EmailMessage()
    message["Subject"] = build_verification_subject(business_name)
    message["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
    message["To"] = destination
    message.set_content(
        "\n".join(
            [
                f"Hola,",
                "",
                f"Tu codigo de verificacion para {business_name} es: {code}",
                "",
                f"Este codigo vence en {VERIFICATION_CODE_TTL_MINUTES} minutos.",
                "Si no creaste esta cuenta, puedes ignorar este correo.",
            ]
        )
    )

    context = ssl.create_default_context()
    try:
        if SMTP_USE_SSL:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=20) as server:
                if SMTP_USER:
                    server.login(SMTP_USER, SMTP_PASSWORD)
                server.send_message(message)
            return

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.ehlo()
            if SMTP_USE_TLS:
                server.starttls(context=context)
                server.ehlo()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        raise ValueError(f"No fue posible enviar el correo de verificacion: {error}") from error


def twilio_verify_request(path: str, payload: dict[str, str]) -> dict[str, Any]:
    if not whatsapp_is_configured():
        raise ValueError("La verificacion por WhatsApp requiere Twilio Verify configurado.")

    token = base64.b64encode(f"{TWILIO_ACCOUNT_SID}:{TWILIO_AUTH_TOKEN}".encode("utf-8")).decode("ascii")
    request = urllib_request.Request(
        f"{TWILIO_VERIFY_BASE_URL}{path}",
        data=urlencode(payload).encode("utf-8"),
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib_request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib_error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="ignore")
        raise ValueError(f"Twilio Verify rechazo la solicitud de WhatsApp ({error.code}). {detail}".strip()) from error
    except urllib_error.URLError as error:
        raise ValueError("No fue posible conectar con Twilio Verify desde el servidor.") from error


def twilio_messaging_request(payload: dict[str, Any]) -> dict[str, Any]:
    if not whatsapp_messaging_is_configured():
        raise ValueError("Configura TWILIO_WHATSAPP_FROM para enviar notificaciones por WhatsApp.")

    token = base64.b64encode(f"{TWILIO_ACCOUNT_SID}:{TWILIO_AUTH_TOKEN}".encode("utf-8")).decode("ascii")
    request = urllib_request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{quote(TWILIO_ACCOUNT_SID)}/Messages.json",
        data=urlencode({key: value for key, value in payload.items() if value not in {None, ""}}).encode("utf-8"),
        headers={
            "Authorization": f"Basic {token}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib_request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib_error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="ignore")
        raise ValueError(f"Twilio rechazo el mensaje de WhatsApp ({error.code}). {detail}".strip()) from error
    except urllib_error.URLError as error:
        raise ValueError("No fue posible conectar con Twilio Messaging desde el servidor.") from error


def send_whatsapp_verification(destination: str) -> dict[str, Any]:
    payload = twilio_verify_request(
        f"/Services/{quote(TWILIO_VERIFY_SERVICE_SID)}/Verifications",
        {
            "To": destination,
            "Channel": "whatsapp",
        },
    )
    if str(payload.get("status") or "").strip().lower() != "pending":
        raise ValueError("Twilio Verify no dejo la verificacion en estado pendiente.")
    return payload


def check_whatsapp_verification(destination: str, code: str) -> bool:
    payload = twilio_verify_request(
        f"/Services/{quote(TWILIO_VERIFY_SERVICE_SID)}/VerificationCheck",
        {
            "To": destination,
            "Code": code,
        },
    )
    return str(payload.get("status") or "").strip().lower() == "approved"


def log_booking_notification(
    connection: Any,
    business_id: int,
    booking_id: int,
    channel: str,
    event_type: str,
    destination: str,
    provider_sid: str,
    status: str,
    message_preview: str,
) -> None:
    connection.execute(
        """
        INSERT INTO booking_notifications (
            business_id, booking_id, channel, event_type, destination, provider_sid,
            status, message_preview, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business_id,
            booking_id,
            channel,
            event_type,
            destination,
            provider_sid,
            status,
            truncate_preview(message_preview),
            utc_now(),
        ),
    )


def build_booking_whatsapp_message(event_type: str, business: dict[str, Any], booking: dict[str, Any]) -> str:
    business_name = str(business.get("business_name") or "tu negocio").strip()
    customer_name = str(booking.get("customer_name") or "cliente").strip()
    service_name = str(booking.get("service_name") or "tu servicio").strip()
    schedule_line = f"{str(booking.get('day_label') or '').strip()} {str(booking.get('slot_label') or '').strip()}".strip()
    booking_status = booking_status_label(str(booking.get("status") or "pending"))

    if event_type == "booking_created":
        return (
            f"Hola {customer_name}, tu reserva en {business_name} fue registrada para "
            f"{service_name} el {schedule_line}. Te confirmaremos cualquier novedad por este WhatsApp."
        )
    if event_type == "booking_reminder":
        return (
            f"Hola {customer_name}, te recordamos tu cita en {business_name}: "
            f"{service_name}, {schedule_line}. Si necesitas moverla, respondemos por aqui."
        )
    return (
        f"Hola {customer_name}, tu reserva en {business_name} ahora esta {booking_status}. "
        f"Servicio: {service_name}. Horario: {schedule_line}."
    )


def send_booking_whatsapp_notification(
    connection: Any,
    business: dict[str, Any],
    booking: dict[str, Any],
    event_type: str,
) -> dict[str, Any] | None:
    if not whatsapp_messaging_is_configured():
        return None

    destination = format_whatsapp_destination(str(booking.get("phone") or ""))
    if not destination:
        raise ValueError("El número del cliente no es válido para WhatsApp.")

    template_sid = {
        "booking_created": TWILIO_WHATSAPP_TEMPLATE_BOOKING_CREATED,
        "booking_updated": TWILIO_WHATSAPP_TEMPLATE_BOOKING_UPDATED,
        "booking_reminder": TWILIO_WHATSAPP_TEMPLATE_BOOKING_REMINDER,
    }.get(event_type, "")
    message_text = build_booking_whatsapp_message(event_type, business, booking)

    payload: dict[str, Any] = {
        "From": TWILIO_WHATSAPP_FROM,
        "To": destination,
    }
    if template_sid:
        payload["ContentSid"] = template_sid
        payload["ContentVariables"] = json.dumps(
            {
                "1": str(booking.get("customer_name") or "").strip(),
                "2": str(business.get("business_name") or "").strip(),
                "3": str(booking.get("service_name") or "").strip(),
                "4": f"{str(booking.get('day_label') or '').strip()} {str(booking.get('slot_label') or '').strip()}".strip(),
                "5": booking_status_label(str(booking.get("status") or "pending")),
            }
        )
    elif TWILIO_WHATSAPP_ALLOW_FREEFORM:
        payload["Body"] = message_text
    else:
        raise ValueError("Falta una plantilla de WhatsApp para este tipo de notificaci?n.")

    response = twilio_messaging_request(payload)
    log_booking_notification(
        connection,
        int(business["id"]),
        int(booking["id"]),
        "whatsapp",
        event_type,
        destination,
        str(response.get("sid") or ""),
        str(response.get("status") or "queued"),
        message_text,
    )
    return response


def queue_manual_booking_whatsapp_notification(
    connection: Any,
    business: dict[str, Any],
    booking: dict[str, Any],
    event_type: str,
) -> None:
    destination = format_whatsapp_destination(str(booking.get("phone") or "")) or str(booking.get("phone") or "")
    message_text = build_booking_whatsapp_message(event_type, business, booking)
    log_booking_notification(
        connection,
        int(business["id"]),
        int(booking["id"]),
        "whatsapp_web",
        event_type,
        destination,
        "",
        "manual_ready",
        message_text,
    )


def normalize_amount(value: Any, fallback: int) -> int:
    if value in {None, ""}:
        return fallback
    if isinstance(value, Decimal):
        numeric = int(value)
    else:
        try:
            numeric = int(round(float(value)))
        except (TypeError, ValueError):
            return fallback
    return numeric if numeric >= 1000 else fallback


def slugify(value: str) -> str:
    cleaned = "".join(char.lower() if char.isalnum() else "-" for char in value.strip())
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or DEFAULT_STATE["publicSlug"]


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 150_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_value: str) -> bool:
    try:
        salt_hex, digest_hex = stored_value.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False

    attempt = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 150_000)
    return secrets.compare_digest(attempt, expected)


def build_invoice_number() -> str:
    now = datetime.now(UTC)
    return f"RY-{now:%Y%m%d}-{secrets.randbelow(9000) + 1000}"


def format_link(slug: str) -> str:
    return f"/booking.html?slug={slug}"


def get_wompi_environment() -> str:
    if WOMPI_ENV in {"prod", "production"}:
        return "prod"
    if WOMPI_ENV in {"test", "sandbox"}:
        return "test"
    if WOMPI_PUBLIC_KEY.startswith("pub_prod_"):
        return "prod"
    return "test"


def get_wompi_api_base_url() -> str:
    return "https://production.wompi.co/v1" if get_wompi_environment() == "prod" else "https://sandbox.wompi.co/v1"


def wompi_is_configured() -> bool:
    return bool(WOMPI_PUBLIC_KEY and WOMPI_INTEGRITY_SECRET)


def wompi_webhook_ready() -> bool:
    return wompi_is_configured() and bool(WOMPI_EVENTS_SECRET)


def format_iso_utc(value: datetime) -> str:
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_payment_reference(business_id: int) -> str:
    return f"RY-{business_id}-{int(datetime.now(UTC).timestamp())}-{secrets.token_hex(3)}"


def get_base_url(handler: "AppHandler") -> str:
    if APP_BASE_URL:
        return APP_BASE_URL

    forwarded_proto = (handler.headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip()
    forwarded_host = (handler.headers.get("X-Forwarded-Host") or "").split(",", 1)[0].strip()
    host = forwarded_host or (handler.headers.get("Host") or f"{HOST}:{PORT}")
    scheme = forwarded_proto or "http"
    return f"{scheme}://{host}".rstrip("/")


def get_wompi_redirect_url(handler: "AppHandler", reference: str) -> str:
    base_url = get_base_url(handler)
    parsed = urlparse(base_url)
    hostname = (parsed.hostname or "").strip().lower()

    # Wompi rechaza redirecciones locales o no seguras en Web Checkout.
    if parsed.scheme != "https" or hostname in {"127.0.0.1", "localhost", "0.0.0.0"}:
        return ""

    return f"{base_url}/checkout.html?reference={reference}"


def sanitize_phone_number(value: str) -> tuple[str, str]:
    digits = "".join(char for char in value if char.isdigit())
    if digits.startswith("57") and len(digits) > 10:
        return "+57", digits[2:]
    if digits:
        return "+57", digits[-10:]
    return "+57", ""


def create_wompi_integrity_signature(
    reference: str,
    amount_in_cents: int,
    currency: str,
    expiration_time: str,
) -> str:
    payload = f"{reference}{amount_in_cents}{currency}{expiration_time}{WOMPI_INTEGRITY_SECRET}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalize_payment_method(method_type: str | None) -> str:
    raw = str(method_type or "").strip().upper()
    aliases = {
        "CARD": "card",
        "NEQUI": "nequi",
        "PSE": "pse",
        "BANCOLOMBIA_TRANSFER": "bancolombia",
        "BANCOLOMBIA_TRANSFER_TOKEN": "bancolombia",
        "BANCOLOMBIA_QR": "bancolombia_qr",
        "BANCOLOMBIA_COLLECT": "corresponsal",
        "DAVIPLATA": "daviplata",
        "PCOL": "pcol",
    }
    return aliases.get(raw, raw.lower() or "wompi")


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def get_dict_path(source: dict[str, Any], dotted_path: str) -> str:
    current: Any = source
    for part in dotted_path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        else:
            current = None
        if current is None:
            break
    if current is None:
        return ""
    if isinstance(current, bool):
        return "true" if current else "false"
    return str(current)


def verify_wompi_event_signature(payload: dict[str, Any]) -> bool:
    if not WOMPI_EVENTS_SECRET:
        return False

    signature = payload.get("signature") or {}
    properties = signature.get("properties") or []
    timestamp = payload.get("timestamp")
    data = payload.get("data") or {}
    checksum = str(signature.get("checksum") or "").strip().upper()
    if not properties or timestamp in {None, ""} or not checksum:
        return False

    base = "".join(get_dict_path(data, str(item)) for item in properties)
    raw = f"{base}{timestamp}{WOMPI_EVENTS_SECRET}"
    calculated = hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()
    return calculated == checksum


def fetch_wompi_transaction(transaction_id: str) -> dict[str, Any]:
    if not WOMPI_PUBLIC_KEY:
        raise ValueError("Falta la llave pública de Wompi en el servidor")

    url = f"{get_wompi_api_base_url()}/transactions/{quote(transaction_id)}"
    request = urllib_request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {WOMPI_PUBLIC_KEY}",
        },
        method="GET",
    )

    try:
        with urllib_request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib_error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="ignore")
        raise ValueError(f"No fue posible consultar Wompi ({error.code}). {detail}".strip()) from error
    except urllib_error.URLError as error:
        raise ValueError("No fue posible conectar con Wompi desde el servidor") from error

    data = payload.get("data")
    if not isinstance(data, dict):
        raise ValueError("La respuesta de Wompi no contiene una transacción válida")

    return data


def parse_json(handler: "AppHandler") -> dict[str, Any]:
    content_length = int(handler.headers.get("Content-Length") or 0)
    if content_length <= 0:
        return {}

    try:
        raw = handler.rfile.read(content_length)
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("JSON inválido") from error


def send_json(handler: "AppHandler", status: int, payload: dict[str, Any]) -> None:
    raw = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def expire_pending_verification_challenges(connection: Any, business_id: int) -> None:
    now = utc_now()
    rows = connection.execute(
        """
        SELECT id, expires_at
        FROM verification_challenges
        WHERE business_id = ? AND status = 'pending'
        """,
        (business_id,),
    ).fetchall()
    for row in rows:
        expires_at = str(row["expires_at"] or "").strip()
        if not expires_at:
            continue
        expires_moment = parse_datetime(expires_at)
        if expires_moment and expires_moment <= parse_datetime(now):
            connection.execute(
                "UPDATE verification_challenges SET status = 'expired', updated_at = ? WHERE id = ?",
                (now, row["id"]),
            )


def latest_verification_challenge(connection: Any, business_id: int, method: str = "") -> dict[str, Any] | None:
    expire_pending_verification_challenges(connection, business_id)
    params: list[Any] = [business_id]
    query = """
        SELECT *
        FROM verification_challenges
        WHERE business_id = ?
    """
    if method:
        query += " AND method = ?"
        params.append(method)
    query += " ORDER BY id DESC LIMIT 1"
    return connection.execute(query, tuple(params)).fetchone()


def latest_pending_verification_challenge(connection: Any, business_id: int, method: str = "") -> dict[str, Any] | None:
    expire_pending_verification_challenges(connection, business_id)
    params: list[Any] = [business_id]
    query = """
        SELECT *
        FROM verification_challenges
        WHERE business_id = ? AND status = 'pending'
    """
    if method:
        query += " AND method = ?"
        params.append(method)
    query += " ORDER BY id DESC LIMIT 1"
    return connection.execute(query, tuple(params)).fetchone()


def cancel_pending_verification_challenges(connection: Any, business_id: int) -> None:
    connection.execute(
        """
        UPDATE verification_challenges
        SET status = 'cancelled', updated_at = ?
        WHERE business_id = ? AND status = 'pending'
        """,
        (utc_now(), business_id),
    )


def build_verification_state(connection: Any, business: dict[str, Any]) -> dict[str, Any]:
    method = normalize_verification_method(business.get("verification_method"))
    challenge = latest_pending_verification_challenge(connection, business["id"], method) or latest_verification_challenge(
        connection, business["id"], method
    )
    status = str(business.get("verification_status") or "pending").strip().lower() or "pending"
    destination = verification_destination_mask(method, business)

    if challenge and challenge.get("destination"):
        destination = mask_phone(challenge["destination"]) if method == "whatsapp" else mask_email(challenge["destination"])

    return {
        "status": "verified" if status == "verified" else "pending",
        "method": method,
        "methodLabel": verification_method_label(method),
        "maskedDestination": destination,
        "verifiedAt": str(business.get("verification_verified_at") or ""),
        "expiresAt": str(challenge.get("expires_at") or "") if challenge else "",
        "resendAvailableAt": verification_resend_available_at(str(challenge.get("created_at") or utc_now()))
        if challenge
        else "",
        "availableMethods": available_verification_methods(),
    }


def require_verified_business(handler: "AppHandler", business: dict[str, Any]) -> bool:
    return True


def cooldown_active(challenge: dict[str, Any] | None) -> bool:
    if not challenge:
        return False
    available_at = parse_datetime(verification_resend_available_at(str(challenge.get("created_at") or "")))
    if available_at is None:
        return False
    return datetime.now(UTC) < available_at


def send_verification_challenge(
    connection: Any,
    business_id: int,
    requested_method: str | None = None,
) -> dict[str, Any]:
    business = connection.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    if business is None:
        raise ValueError("Negocio no encontrado")

    if str(business.get("verification_status") or "").strip().lower() == "verified":
        return build_verification_state(connection, business)

    method = normalize_verification_method(requested_method or business.get("verification_method"))
    channels = verification_channels()
    if not channels.get(method):
        if method == "whatsapp":
            raise ValueError("La verificaci?n por WhatsApp a?n no est? configurada en el servidor.")
        raise ValueError("La verificaci?n por correo a?n no est? configurada en el servidor.")

    previous = latest_pending_verification_challenge(connection, business_id, method)
    if cooldown_active(previous):
        raise ValueError("Espera unos segundos antes de solicitar otro codigo.")

    cancel_pending_verification_challenges(connection, business_id)
    now = utc_now()

    connection.execute(
        """
        UPDATE businesses
        SET verification_status = ?, verification_method = ?, verification_verified_at = ?, updated_at = ?
        WHERE id = ?
        """,
        ("pending", method, "", now, business_id),
    )

    if method == "whatsapp":
        destination = format_whatsapp_e164(str(business["whatsapp"] or ""))
        if not destination:
            raise ValueError("El número de WhatsApp no es válido para verificación.")
        response = send_whatsapp_verification(destination)
        connection.execute(
            """
            INSERT INTO verification_challenges (
                business_id, method, destination, provider, provider_sid, code_hash, status,
                attempt_count, expires_at, verified_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                business_id,
                "whatsapp",
                destination,
                "twilio_verify",
                str(response.get("sid") or ""),
                "",
                "pending",
                0,
                "",
                "",
                now,
                now,
            ),
        )
        refreshed = connection.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
        return build_verification_state(connection, refreshed or business)

    destination = str(business["email"] or "").strip().lower()
    if not destination:
        raise ValueError("El correo del negocio no es válido para verificación.")

    code = generate_verification_code()
    expires_at = verification_expires_at()
    send_email_verification(destination, str(business["business_name"] or "tu negocio"), code)
    connection.execute(
        """
        INSERT INTO verification_challenges (
            business_id, method, destination, provider, provider_sid, code_hash, status,
            attempt_count, expires_at, verified_at, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business_id,
            "email",
            destination,
            "smtp",
            "",
            hash_password(code),
            "pending",
            0,
            expires_at,
            "",
            now,
            now,
        ),
    )
    refreshed = connection.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    return build_verification_state(connection, refreshed or business)


def verify_account_challenge(connection: Any, business_id: int, code: str) -> dict[str, Any]:
    business = connection.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    if business is None:
        raise ValueError("Negocio no encontrado")

    if str(business.get("verification_status") or "").strip().lower() == "verified":
        return build_state(connection, business_id)

    method = normalize_verification_method(business.get("verification_method"))
    challenge = latest_pending_verification_challenge(connection, business_id, method)
    if challenge is None:
        raise ValueError("Solicita un nuevo codigo de verificacion.")

    normalized_code = str(code or "").strip()
    if not normalized_code:
        raise ValueError("Ingresa el codigo de verificacion.")

    approved = False
    if method == "whatsapp":
        approved = check_whatsapp_verification(str(challenge["destination"] or ""), normalized_code)
    else:
        if parse_datetime(str(challenge["expires_at"] or "")) and parse_datetime(str(challenge["expires_at"])) < datetime.now(UTC):
            connection.execute(
                "UPDATE verification_challenges SET status = 'expired', updated_at = ? WHERE id = ?",
                (utc_now(), challenge["id"]),
            )
            raise ValueError("El codigo vencio. Solicita uno nuevo.")
        approved = verify_password(normalized_code, str(challenge["code_hash"] or ""))

    if not approved:
        connection.execute(
            """
            UPDATE verification_challenges
            SET attempt_count = attempt_count + 1, updated_at = ?
            WHERE id = ?
            """,
            (utc_now(), challenge["id"]),
        )
        raise ValueError("El código no es válido. Revisa e intenta otra vez.")

    now = utc_now()
    connection.execute(
        """
        UPDATE verification_challenges
        SET status = 'verified', verified_at = ?, updated_at = ?
        WHERE business_id = ? AND status = 'pending'
        """,
        (now, now, business_id),
    )
    connection.execute(
        """
        UPDATE businesses
        SET verification_status = ?, verification_verified_at = ?, updated_at = ?
        WHERE id = ?
        """,
        ("verified", now, now, business_id),
    )
    return build_state(connection, business_id)


def save_subscription(
    connection: Any,
    business_id: int,
    selected_plan: str,
    status: str,
    method: str,
    payer_name: str,
    payer_email: str,
    invoice_number: str,
    invoice_sent_to: str,
    last_payment_date: str,
    last_amount: int | float,
    next_billing_date: str,
    promo_label: str,
    updated_at: str,
) -> None:
    existing = connection.execute(
        "SELECT business_id FROM subscriptions WHERE business_id = ?",
        (business_id,),
    ).fetchone()

    if existing is None:
        connection.execute(
            """
            INSERT INTO subscriptions (
                business_id, selected_plan, status, method, payer_name, payer_email, invoice_number,
                invoice_sent_to, last_payment_date, last_amount, next_billing_date, promo_label, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                business_id,
                selected_plan,
                status,
                method,
                payer_name,
                payer_email,
                invoice_number,
                invoice_sent_to,
                last_payment_date,
                last_amount,
                next_billing_date,
                promo_label,
                updated_at,
            ),
        )
        return

    connection.execute(
        """
        UPDATE subscriptions
        SET selected_plan = ?, status = ?, method = ?, payer_name = ?, payer_email = ?,
            invoice_number = ?, invoice_sent_to = ?, last_payment_date = ?, last_amount = ?,
            next_billing_date = ?, promo_label = ?, updated_at = ?
        WHERE business_id = ?
        """,
        (
            selected_plan,
            status,
            method,
            payer_name,
            payer_email,
            invoice_number,
            invoice_sent_to,
            last_payment_date,
            last_amount,
            next_billing_date,
            promo_label,
            updated_at,
            business_id,
        ),
    )


def unique_slug(connection: sqlite3.Connection, value: str, exclude_id: int | None = None) -> str:
    base = slugify(value)
    candidate = base
    index = 2

    while True:
        params: list[Any] = [candidate]
        query = "SELECT id FROM businesses WHERE public_slug = ?"
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)

        row = connection.execute(query, params).fetchone()
        if row is None:
            return candidate

        candidate = f"{base}-{index}"
        index += 1


def replace_services(connection: sqlite3.Connection, business_id: int, services: list[dict[str, Any]]) -> None:
    connection.execute("DELETE FROM services WHERE business_id = ?", (business_id,))
    for position, service in enumerate(services):
        default_service = DEFAULT_STATE["services"][min(position, len(DEFAULT_STATE["services"]) - 1)]
        connection.execute(
            """
            INSERT INTO services (
                business_id, position, name, price, duration, badge, mode, image, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                business_id,
                position,
                service.get("name", default_service["name"]),
                service.get("price", default_service["price"]),
                service.get("duration", default_service["duration"]),
                service.get("badge", default_service["badge"]),
                service.get("mode", default_service["mode"]),
                service.get("image", default_service["image"]),
                service.get("description", default_service["description"]),
            ),
        )


def replace_schedule(connection: sqlite3.Connection, business_id: int, schedule: list[dict[str, Any]]) -> None:
    connection.execute("DELETE FROM schedules WHERE business_id = ?", (business_id,))
    for position, item in enumerate(schedule):
        default_day = DEFAULT_STATE["schedule"][min(position, len(DEFAULT_STATE["schedule"]) - 1)]
        connection.execute(
            """
            INSERT INTO schedules (
                business_id, position, day_label, is_open, from_time, to_time
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                business_id,
                position,
                item.get("day", default_day["day"]),
                1 if item.get("open", default_day["open"]) else 0,
                item.get("from", default_day["from"]),
                item.get("to", default_day["to"]),
            ),
        )


def replace_reviews(connection: sqlite3.Connection, business_id: int, reviews: list[dict[str, Any]]) -> None:
    connection.execute("DELETE FROM reviews WHERE business_id = ?", (business_id,))
    for position, review in enumerate(reviews):
        default_review = DEFAULT_STATE["reviews"][min(position, len(DEFAULT_STATE["reviews"]) - 1)]
        reviewer_name = str(review.get("name", default_review["name"]) or "").strip()
        content = str(review.get("content", default_review["content"]) or "").strip()
        if not reviewer_name and not content:
            continue

        try:
            rating = int(review.get("rating", default_review["rating"]))
        except (TypeError, ValueError):
            rating = int(default_review["rating"])
        rating = min(5, max(1, rating))

        connection.execute(
            """
            INSERT INTO reviews (
                business_id, position, reviewer_name, reviewer_city, reviewer_avatar, reviewer_photo,
                rating, content, review_date_label
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                business_id,
                position,
                reviewer_name,
                str(review.get("city", default_review["city"]) or "").strip(),
                str(review.get("avatar", default_review["avatar"]) or default_review["avatar"]).strip()[:50],
                str(review.get("photo", default_review["photo"]) or "").strip(),
                rating,
                content,
                str(review.get("dateLabel", default_review["dateLabel"]) or "").strip(),
            ),
        )


def replace_portfolio(connection: sqlite3.Connection, business_id: int, portfolio: list[dict[str, Any]]) -> None:
    connection.execute("DELETE FROM portfolio_items WHERE business_id = ?", (business_id,))
    for position, item in enumerate(portfolio):
        default_item = DEFAULT_STATE["portfolio"][min(position, len(DEFAULT_STATE["portfolio"]) - 1)]
        title = str(item.get("title", default_item["title"]) or "").strip()
        image = str(item.get("image", default_item["image"]) or "").strip()
        if not title and not image:
            continue
        connection.execute(
            """
            INSERT INTO portfolio_items (business_id, position, title, image)
            VALUES (?, ?, ?, ?)
            """,
            (business_id, position, title, image),
        )


def replace_team(connection: sqlite3.Connection, business_id: int, team: list[dict[str, Any]]) -> None:
    connection.execute("DELETE FROM team_members WHERE business_id = ?", (business_id,))
    for position, member in enumerate(team):
        default_member = DEFAULT_STATE["team"][min(position, len(DEFAULT_STATE["team"]) - 1)]
        name = str(member.get("name", default_member["name"]) or "").strip()
        role = str(member.get("role", default_member["role"]) or "").strip()
        bio = str(member.get("bio", default_member["bio"]) or "").strip()
        image = str(member.get("image", default_member["image"]) or "").strip()
        if not name and not role and not bio and not image:
            continue
        connection.execute(
            """
            INSERT INTO team_members (
                business_id, position, member_name, member_role, member_bio, member_image
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (business_id, position, name, role, bio, image),
        )


def business_by_token(connection: sqlite3.Connection, token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    return connection.execute(
        "SELECT * FROM businesses WHERE session_token = ?",
        (token,),
    ).fetchone()


def auth_business(handler: "AppHandler", connection: sqlite3.Connection) -> sqlite3.Row | None:
    header = handler.headers.get("Authorization") or ""
    if not header.startswith("Bearer "):
        send_json(handler, HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "Sesión requerida"})
        return None

    token = header.split(" ", 1)[1].strip()
    business = business_by_token(connection, token)
    if business is None:
        send_json(handler, HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "Sesión inválida"})
        return None

    return business


def load_services(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM services WHERE business_id = ? ORDER BY position ASC",
        (business_id,),
    ).fetchall()
    if not rows:
        return DEFAULT_STATE["services"]

    return [
        {
            "name": row["name"],
            "price": row["price"],
            "duration": row["duration"],
            "badge": row["badge"],
            "mode": row["mode"],
            "image": row["image"],
            "description": row["description"],
        }
        for row in rows
    ]


def load_schedule(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM schedules WHERE business_id = ? ORDER BY position ASC",
        (business_id,),
    ).fetchall()
    if not rows:
        return DEFAULT_STATE["schedule"]

    return [
        {
            "day": row["day_label"],
            "open": bool(row["is_open"]),
            "from": row["from_time"],
            "to": row["to_time"],
        }
        for row in rows
    ]


def load_reviews(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM reviews WHERE business_id = ? ORDER BY position ASC, id ASC",
        (business_id,),
    ).fetchall()
    if not rows:
        return DEFAULT_STATE["reviews"]

    return [
        {
            "name": row["reviewer_name"],
            "city": row["reviewer_city"],
            "rating": int(row["rating"] or 5),
            "content": row["content"],
            "dateLabel": row["review_date_label"],
            "avatar": row["reviewer_avatar"],
            "photo": row.get("reviewer_photo", ""),
        }
        for row in rows
    ]


def load_portfolio(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM portfolio_items WHERE business_id = ? ORDER BY position ASC, id ASC",
        (business_id,),
    ).fetchall()
    if not rows:
        return DEFAULT_STATE["portfolio"]

    return [
        {
            "title": row["title"],
            "image": row["image"],
        }
        for row in rows
    ]


def load_team(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT * FROM team_members WHERE business_id = ? ORDER BY position ASC, id ASC",
        (business_id,),
    ).fetchall()
    if not rows:
        return DEFAULT_STATE["team"]

    return [
        {
            "name": row["member_name"],
            "role": row["member_role"],
            "bio": row["member_bio"],
            "image": row["member_image"],
        }
        for row in rows
    ]


def load_recent_bookings(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    notification_rows = connection.execute(
        """
        SELECT booking_id, event_type, status, created_at
        FROM booking_notifications
        WHERE business_id = ?
        ORDER BY id DESC
        """,
        (business_id,),
    ).fetchall()
    notification_map: dict[int, dict[str, Any]] = {}
    for row in notification_rows:
        booking_id = int(row["booking_id"])
        if booking_id not in notification_map:
            notification_map[booking_id] = {
                "eventType": row["event_type"],
                "status": row["status"],
                "createdAt": row["created_at"],
            }

    rows = connection.execute(
        """
        SELECT * FROM bookings
        WHERE business_id = ?
        ORDER BY created_at DESC
        LIMIT 12
        """,
        (business_id,),
    ).fetchall()

    return [
        {
            "id": int(row["id"]),
            "customerName": row["customer_name"],
            "phone": row["phone"],
            "email": row["email"],
            "address": row["address"],
            "serviceName": row["service_name"],
            "servicePrice": row["service_price"],
            "serviceMode": row["service_mode"],
            "dayLabel": row["day_label"],
            "slotLabel": row["slot_label"],
            "appointmentDate": row.get("appointment_date", ""),
            "appointmentAt": row.get("appointment_at", ""),
            "reminderDueAt": row.get("reminder_due_at", ""),
            "reminderProcessedAt": row.get("reminder_processed_at", ""),
            "status": row["status"],
            "createdAt": row["created_at"],
            "lastNotification": notification_map.get(int(row["id"]), {}),
        }
        for row in rows
    ]


def load_invoices(connection: sqlite3.Connection, business_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT * FROM billing_events
        WHERE business_id = ?
        ORDER BY created_at DESC
        LIMIT 12
        """,
        (business_id,),
    ).fetchall()

    return [
        {
            "invoiceNumber": row["invoice_number"],
            "planId": row["plan_id"],
            "amount": normalize_amount(row["amount"], get_plan(row["plan_id"])["amount"]),
            "method": row["method"],
            "status": row["status"],
            "sentTo": row["sent_to"],
            "createdAt": row["created_at"],
        }
        for row in rows
    ]


def load_metrics(connection: sqlite3.Connection, business_id: int) -> dict[str, Any]:
    total = connection.execute(
        "SELECT COUNT(*) AS count FROM bookings WHERE business_id = ?",
        (business_id,),
    ).fetchone()["count"]
    pending = connection.execute(
        "SELECT COUNT(*) AS count FROM bookings WHERE business_id = ? AND status = 'pending'",
        (business_id,),
    ).fetchone()["count"]
    latest = connection.execute(
        "SELECT created_at FROM bookings WHERE business_id = ? ORDER BY created_at DESC LIMIT 1",
        (business_id,),
    ).fetchone()

    return {
        "totalBookings": total,
        "pendingBookings": pending,
        "lastBookingAt": latest["created_at"] if latest else "",
    }


def load_booking_for_business(connection: Any, business_id: int, booking_id: int) -> dict[str, Any] | None:
    return connection.execute(
        "SELECT * FROM bookings WHERE id = ? AND business_id = ?",
        (booking_id, business_id),
    ).fetchone()


def mark_booking_reminder_processed(connection: Any, booking_id: int) -> None:
    connection.execute(
        "UPDATE bookings SET reminder_processed_at = ? WHERE id = ?",
        (utc_now(), booking_id),
    )


def refresh_future_booking_reminders(connection: Any, business_id: int, reminder_lead_minutes: int) -> None:
    bookings = connection.execute(
        """
        SELECT id, appointment_date, slot_label, appointment_at
        FROM bookings
        WHERE business_id = ? AND status <> 'cancelled' AND appointment_at <> '' AND reminder_processed_at = ''
        """,
        (business_id,),
    ).fetchall()
    now_utc = utc_now_dt()
    for booking in bookings:
        appointment_local = build_appointment_local_datetime(
            str(booking.get("appointment_date") or "").strip(),
            str(booking.get("slot_label") or "").strip(),
        )
        appointment_at = (
            appointment_local.astimezone(UTC).replace(microsecond=0)
            if appointment_local is not None
            else parse_iso_datetime(booking.get("appointment_at"))
        )
        if appointment_at is None:
            continue
        reminder_due_at = max(now_utc, appointment_at - timedelta(minutes=reminder_lead_minutes))
        connection.execute(
            "UPDATE bookings SET appointment_at = ?, reminder_due_at = ? WHERE id = ?",
            (appointment_at.isoformat(), reminder_due_at.isoformat(), int(booking["id"])),
        )


def send_booking_notification_if_enabled(
    connection: Any,
    business: dict[str, Any],
    booking: dict[str, Any],
    event_type: str,
) -> None:
    settings = {
        "booking_created": bool(business.get("notify_booking_created_whatsapp")),
        "booking_updated": bool(business.get("notify_booking_updates_whatsapp")),
        "booking_reminder": bool(business.get("notify_booking_reminders_whatsapp")),
    }
    if not settings.get(event_type):
        return
    if not whatsapp_messaging_is_configured():
        queue_manual_booking_whatsapp_notification(connection, business, booking, event_type)
        return
    try:
        send_booking_whatsapp_notification(connection, business, booking, event_type)
    except ValueError as error:
        destination = format_whatsapp_destination(str(booking.get("phone") or "")) or str(booking.get("phone") or "")
        log_booking_notification(
            connection,
            int(business["id"]),
            int(booking["id"]),
            "whatsapp",
            event_type,
            destination,
            "",
            "failed",
            str(error),
        )


def update_booking_status(
    connection: Any,
    business: dict[str, Any],
    booking_id: int,
    status: str,
) -> dict[str, Any]:
    booking = load_booking_for_business(connection, int(business["id"]), booking_id)
    if booking is None:
        raise ValueError("No encontramos esa reserva en tu cuenta.")

    normalized_status = str(status or "").strip().lower()
    if normalized_status not in {"pending", "confirmed", "cancelled"}:
        raise ValueError("El estado de la reserva no es válido.")

    connection.execute(
        "UPDATE bookings SET status = ? WHERE id = ? AND business_id = ?",
        (normalized_status, booking_id, int(business["id"])),
    )
    updated = load_booking_for_business(connection, int(business["id"]), booking_id) or booking
    send_booking_notification_if_enabled(connection, business, updated, "booking_updated")
    return build_state(connection, int(business["id"]))


def send_booking_reminder(
    connection: Any,
    business: dict[str, Any],
    booking_id: int,
) -> dict[str, Any]:
    booking = load_booking_for_business(connection, int(business["id"]), booking_id)
    if booking is None:
        raise ValueError("No encontramos esa reserva en tu cuenta.")
    if not whatsapp_messaging_is_configured():
        queue_manual_booking_whatsapp_notification(connection, business, booking, "booking_reminder")
        mark_booking_reminder_processed(connection, int(booking["id"]))
        return build_state(connection, int(business["id"]))
    try:
        send_booking_whatsapp_notification(connection, business, booking, "booking_reminder")
        mark_booking_reminder_processed(connection, int(booking["id"]))
    except ValueError as error:
        destination = format_whatsapp_destination(str(booking.get("phone") or "")) or str(booking.get("phone") or "")
        log_booking_notification(
            connection,
            int(business["id"]),
            int(booking["id"]),
            "whatsapp",
            "booking_reminder",
            destination,
            "",
            "failed",
            str(error),
        )
        mark_booking_reminder_processed(connection, int(booking["id"]))
        raise
    return build_state(connection, int(business["id"]))


def process_due_booking_reminders() -> int:
    if not whatsapp_messaging_is_configured():
        return 0

    processed = 0
    with get_db() as connection:
        due_rows = connection.execute(
            """
            SELECT b.id
            FROM bookings b
            INNER JOIN businesses bs ON bs.id = b.business_id
            WHERE bs.notify_booking_reminders_whatsapp = 1
              AND b.status <> 'cancelled'
              AND b.appointment_at <> ''
              AND b.reminder_due_at <> ''
              AND b.reminder_processed_at = ''
              AND b.reminder_due_at <= ?
            ORDER BY b.reminder_due_at ASC
            LIMIT 20
            """,
            (utc_now(),),
        ).fetchall()

        for row in due_rows:
            booking = connection.execute("SELECT * FROM bookings WHERE id = ?", (int(row["id"]),)).fetchone()
            if booking is None:
                continue
            business = connection.execute(
                "SELECT * FROM businesses WHERE id = ?",
                (int(booking["business_id"]),),
            ).fetchone()
            if business is None:
                continue

            try:
                send_booking_whatsapp_notification(connection, business, booking, "booking_reminder")
            except ValueError as error:
                destination = format_whatsapp_destination(str(booking.get("phone") or "")) or str(booking.get("phone") or "")
                log_booking_notification(
                    connection,
                    int(business["id"]),
                    int(booking["id"]),
                    "whatsapp",
                    "booking_reminder",
                    destination,
                    "",
                    "failed",
                    str(error),
                )
            finally:
                mark_booking_reminder_processed(connection, int(booking["id"]))
                processed += 1

    return processed


def reminder_worker_loop() -> None:
    delay_seconds = max(30, BOOKING_REMINDER_POLL_SECONDS)
    while True:
        try:
            process_due_booking_reminders()
        except Exception as error:  # pragma: no cover - depende del entorno local
            print(f"[reminder-worker] {error}")
        time.sleep(delay_seconds)


def build_state(connection: sqlite3.Connection, business_id: int) -> dict[str, Any]:
    business = connection.execute(
        "SELECT * FROM businesses WHERE id = ?",
        (business_id,),
    ).fetchone()
    if business is None:
        raise ValueError("Negocio no encontrado")

    subscription = connection.execute(
        "SELECT * FROM subscriptions WHERE business_id = ?",
        (business_id,),
    ).fetchone()
    plan = get_plan(subscription["selected_plan"] if subscription else None)
    last_amount = normalize_amount(subscription["last_amount"], plan["amount"]) if subscription else plan["amount"]

    return {
        "businessName": business["business_name"],
        "ownerName": business["owner_name"],
        "ownerEmail": business["email"],
        "category": business["category"],
        "city": business["city"],
        "address": business["address"],
        "whatsapp": business["whatsapp"],
        "coverTag": business["cover_tag"],
        "coverImage": business["cover_image"],
        "about": business["about"],
        "publicHeadline": business["public_headline"],
        "publicSubheadline": business["public_subheadline"],
        "bookingPanelLabel": business["booking_panel_label"],
        "confirmationNote": business["confirmation_note"],
        "supportMessage": business["support_message"],
        "publicSlug": business["public_slug"],
        "settings": {
            "optionalEmail": bool(business["optional_email"]),
            "allowHomeService": bool(business["allow_home_service"]),
            "notifyBookingCreatedWhatsapp": bool(business.get("notify_booking_created_whatsapp")),
            "notifyBookingUpdatesWhatsapp": bool(business.get("notify_booking_updates_whatsapp")),
            "notifyBookingRemindersWhatsapp": bool(business.get("notify_booking_reminders_whatsapp")),
            "reminderLeadMinutes": normalize_reminder_lead_minutes(business.get("reminder_lead_minutes")),
        },
        "verification": build_verification_state(connection, business),
        "billing": {
            "selectedPlan": subscription["selected_plan"] if subscription else plan["id"],
            "status": subscription["status"] if subscription else "pending",
            "method": subscription["method"] if subscription else "",
            "payerName": subscription["payer_name"] if subscription else "",
            "payerEmail": subscription["payer_email"] if subscription else "",
            "invoiceNumber": subscription["invoice_number"] if subscription else "",
            "invoiceSentTo": subscription["invoice_sent_to"] if subscription else business["email"],
            "lastPaymentDate": subscription["last_payment_date"] if subscription else "",
            "lastAmount": last_amount,
            "nextBillingDate": subscription["next_billing_date"] if subscription else "",
            "promoLabel": subscription["promo_label"] if subscription else plan["promoLabel"],
        },
        "schedule": load_schedule(connection, business_id),
        "services": load_services(connection, business_id),
        "portfolio": load_portfolio(connection, business_id),
        "team": load_team(connection, business_id),
        "reviews": load_reviews(connection, business_id),
        "recentBookings": load_recent_bookings(connection, business_id),
        "invoices": load_invoices(connection, business_id),
        "metrics": load_metrics(connection, business_id),
        "publicLink": format_link(business["public_slug"]),
    }


def build_public_state(full_state: dict[str, Any]) -> dict[str, Any]:
    return {
        "businessName": full_state["businessName"],
        "category": full_state["category"],
        "city": full_state["city"],
        "address": full_state["address"],
        "whatsapp": full_state["whatsapp"],
        "coverTag": full_state["coverTag"],
        "coverImage": full_state["coverImage"],
        "about": full_state["about"],
        "publicHeadline": full_state["publicHeadline"],
        "publicSubheadline": full_state["publicSubheadline"],
        "bookingPanelLabel": full_state["bookingPanelLabel"],
        "confirmationNote": full_state["confirmationNote"],
        "supportMessage": full_state["supportMessage"],
        "settings": full_state["settings"],
        "schedule": full_state["schedule"],
        "services": full_state["services"],
        "portfolio": full_state["portfolio"],
        "team": full_state["team"],
        "reviews": full_state["reviews"],
        "publicSlug": full_state["publicSlug"],
        "publicLink": full_state["publicLink"],
    }


def load_payment_attempt_by_reference(connection: sqlite3.Connection, reference: str) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM payment_attempts WHERE reference = ?",
        (reference,),
    ).fetchone()


def map_wompi_status(status: str | None) -> str:
    raw = str(status or "").strip().upper()
    if raw == "APPROVED":
        return "approved"
    if raw in {"DECLINED", "VOIDED"}:
        return "declined"
    if raw == "ERROR":
        return "error"
    return "pending"


def finalize_wompi_checkout(
    connection: sqlite3.Connection,
    attempt: sqlite3.Row,
    transaction: dict[str, Any],
) -> None:
    if str(transaction.get("status") or "").strip().upper() != "APPROVED":
        return

    plan = get_plan(attempt["selected_plan"])
    payment_moment = (
        parse_datetime(str(transaction.get("finalized_at") or ""))
        or parse_datetime(str(transaction.get("created_at") or ""))
        or datetime.now(UTC)
    ).astimezone(UTC)
    payment_date = payment_moment.replace(microsecond=0).isoformat()
    next_billing_date = (payment_moment + timedelta(days=plan["days"])).replace(microsecond=0).isoformat()
    invoice_number = attempt["invoice_number"] or build_invoice_number()
    method = normalize_payment_method(transaction.get("payment_method_type") or attempt["wompi_method_type"])
    updated_at = utc_now()

    connection.execute(
        "UPDATE businesses SET owner_name = ?, updated_at = ? WHERE id = ?",
        (attempt["payer_name"], updated_at, attempt["business_id"]),
    )

    connection.execute(
        """
        UPDATE payment_attempts
        SET status = ?, invoice_number = ?, updated_at = ?
        WHERE reference = ?
        """,
        ("approved", invoice_number, updated_at, attempt["reference"]),
    )

    save_subscription(
        connection,
        attempt["business_id"],
        plan["id"],
        "verified",
        method,
        attempt["payer_name"],
        attempt["invoice_email"],
        invoice_number,
        attempt["invoice_email"],
        payment_date,
        plan["amount"],
        next_billing_date,
        plan["promoLabel"],
        updated_at,
    )

    existing_invoice = connection.execute(
        "SELECT id FROM billing_events WHERE invoice_number = ?",
        (invoice_number,),
    ).fetchone()
    if existing_invoice is None:
        connection.execute(
            """
            INSERT INTO billing_events (
                business_id, invoice_number, plan_id, amount, method, status, sent_to, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                attempt["business_id"],
                invoice_number,
                plan["id"],
                plan["amount"],
                method,
                "verified",
                attempt["invoice_email"],
                payment_date,
            ),
        )


def sync_wompi_transaction(
    connection: sqlite3.Connection,
    transaction: dict[str, Any],
    environment: str = "",
) -> sqlite3.Row | None:
    reference = str(transaction.get("reference") or "").strip()
    if not reference:
        raise ValueError("La transaccion de Wompi no tiene referencia")

    attempt = load_payment_attempt_by_reference(connection, reference)
    if attempt is None:
        return None

    normalized_status = map_wompi_status(transaction.get("status"))
    updated_at = utc_now()
    connection.execute(
        """
        UPDATE payment_attempts
        SET wompi_transaction_id = ?,
            wompi_status = ?,
            wompi_method_type = ?,
            wompi_environment = ?,
            status = ?,
            raw_response = ?,
            updated_at = ?
        WHERE reference = ?
        """,
        (
            str(transaction.get("id") or attempt["wompi_transaction_id"] or ""),
            str(transaction.get("status") or attempt["wompi_status"] or ""),
            str(transaction.get("payment_method_type") or attempt["wompi_method_type"] or ""),
            environment or attempt["wompi_environment"] or get_wompi_environment(),
            normalized_status,
            json.dumps(transaction, ensure_ascii=True),
            updated_at,
            reference,
        ),
    )

    refreshed_attempt = load_payment_attempt_by_reference(connection, reference)
    if refreshed_attempt is not None and normalized_status == "approved":
        finalize_wompi_checkout(connection, refreshed_attempt, transaction)
        refreshed_attempt = load_payment_attempt_by_reference(connection, reference)

    return refreshed_attempt


def prepare_wompi_checkout(
    handler: "AppHandler",
    connection: sqlite3.Connection,
    business_id: int,
    payload: dict[str, Any],
) -> dict[str, Any]:
    if not wompi_is_configured():
        raise ValueError("Configura WOMPI_PUBLIC_KEY y WOMPI_INTEGRITY_SECRET en el servidor antes de cobrar.")

    business = connection.execute(
        "SELECT business_name, whatsapp, city, address FROM businesses WHERE id = ?",
        (business_id,),
    ).fetchone()
    if business is None:
        raise ValueError("Negocio no encontrado")

    plan = get_plan(str(payload.get("selectedPlan") or "monthly"))
    payer_name = str(payload.get("payerName") or "").strip()
    invoice_email = str(payload.get("invoiceEmail") or "").strip().lower()
    if not payer_name or not invoice_email:
        raise ValueError("Nombre del pagador y correo de factura son obligatorios")

    amount_in_cents = int(plan["amount"]) * 100
    currency = "COP"
    reference = build_payment_reference(business_id)
    expiration_time = format_iso_utc(datetime.now(UTC) + timedelta(minutes=30))
    redirect_url = get_wompi_redirect_url(handler, reference)
    integrity = create_wompi_integrity_signature(reference, amount_in_cents, currency, expiration_time)
    phone_prefix, phone_number = sanitize_phone_number(str(business["whatsapp"] or ""))
    now = utc_now()

    connection.execute(
        """
        INSERT INTO payment_attempts (
            business_id, reference, selected_plan, amount_cents, currency, status, payer_name,
            invoice_email, redirect_url, expiration_time, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business_id,
            reference,
            plan["id"],
            amount_in_cents,
            currency,
            "pending",
            payer_name,
            invoice_email,
            redirect_url,
            expiration_time,
            now,
            now,
        ),
    )

    customer_data: dict[str, Any] = {
        "email": invoice_email,
        "fullName": payer_name,
    }
    if phone_number:
        customer_data["phoneNumber"] = phone_number
        customer_data["phoneNumberPrefix"] = phone_prefix

    shipping_address = {
        "addressLine1": str(business["address"] or "").strip(),
        "city": str(business["city"] or "").strip(),
        "phoneNumber": phone_number,
        "region": str(business["city"] or "").strip(),
        "country": "CO",
    }
    if not shipping_address["addressLine1"] or not shipping_address["city"]:
        shipping_address = None

    return {
        "reference": reference,
        "currency": currency,
        "amountInCents": amount_in_cents,
        "publicKey": WOMPI_PUBLIC_KEY,
        "redirectUrl": redirect_url,
        "expirationTime": expiration_time,
        "signature": {"integrity": integrity},
        "customerData": customer_data,
        "shippingAddress": shipping_address,
        "webhookReady": wompi_webhook_ready(),
        "environment": get_wompi_environment(),
    }


def verify_wompi_payment(
    connection: sqlite3.Connection,
    business_id: int,
    transaction_id: str,
    reference: str = "",
) -> dict[str, Any]:
    if transaction_id:
        transaction = fetch_wompi_transaction(transaction_id)
        reference = str(transaction.get("reference") or "").strip()
        attempt = load_payment_attempt_by_reference(connection, reference)
        if attempt is None or attempt["business_id"] != business_id:
            raise ValueError("No encontramos este pago en tu cuenta")

        attempt = sync_wompi_transaction(connection, transaction, get_wompi_environment())
        if attempt is None:
            raise ValueError("No encontramos este pago en el sistema")
        wompi_status = str(transaction.get("status") or "")
        transaction_id = str(transaction.get("id") or "")
    else:
        if not reference:
            raise ValueError("Falta el identificador o la referencia del pago")
        attempt = load_payment_attempt_by_reference(connection, reference)
        if attempt is None or attempt["business_id"] != business_id:
            raise ValueError("No encontramos este pago en tu cuenta")
        wompi_status = str(attempt["wompi_status"] or "")
        transaction_id = str(attempt["wompi_transaction_id"] or "")

    return {
        "reference": reference,
        "status": attempt["status"],
        "wompiStatus": wompi_status,
        "transactionId": transaction_id,
        "state": build_state(connection, business_id),
    }


def process_wompi_event(connection: sqlite3.Connection, payload: dict[str, Any]) -> dict[str, Any]:
    if not WOMPI_EVENTS_SECRET:
        raise ValueError("Configura WOMPI_EVENTS_SECRET para recibir eventos de Wompi")
    if not verify_wompi_event_signature(payload):
        raise ValueError("La firma del evento de Wompi no es válida")

    if payload.get("event") != "transaction.updated":
        return {"ok": True, "ignored": True}

    data = payload.get("data") or {}
    transaction = data.get("transaction")
    if not isinstance(transaction, dict):
        raise ValueError("El evento no incluye una transacción válida")

    sync_wompi_transaction(connection, transaction, str(payload.get("environment") or ""))
    return {"ok": True}


def create_business(connection: sqlite3.Connection, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    email = str(payload.get("email") or "").strip().lower()
    password = str(payload.get("password") or "").strip()
    business_name = str(payload.get("businessName") or "").strip() or DEFAULT_STATE["businessName"]
    owner_name = str(payload.get("ownerName") or "").strip() or DEFAULT_STATE["ownerName"]
    category = str(payload.get("category") or "").strip() or DEFAULT_STATE["category"]
    whatsapp = str(payload.get("whatsapp") or "").strip() or DEFAULT_STATE["whatsapp"]
    verification_method = normalize_verification_method(payload.get("verificationMethod"))

    if not email or not password:
        raise ValueError("Correo y contraseña son obligatorios")

    if connection.execute("SELECT 1 FROM businesses WHERE email = ?", (email,)).fetchone():
        raise ValueError("Ya existe una cuenta con ese correo")

    timestamp = utc_now()
    session_token = secrets.token_urlsafe(24)
    public_slug = unique_slug(connection, business_name)

    cursor = connection.execute(
        """
        INSERT INTO businesses (
            email, password_hash, session_token, business_name, owner_name, category, city, address,
            whatsapp, cover_tag, cover_image, about, public_headline, public_subheadline,
            booking_panel_label, confirmation_note, support_message, public_slug,
            optional_email, allow_home_service, notify_booking_created_whatsapp,
            notify_booking_updates_whatsapp, notify_booking_reminders_whatsapp, reminder_lead_minutes,
            verification_status, verification_method, verification_verified_at, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            email,
            hash_password(password),
            session_token,
            business_name,
            owner_name,
            category,
            DEFAULT_STATE["city"],
            DEFAULT_STATE["address"],
            whatsapp,
            category,
            DEFAULT_STATE["coverImage"],
            DEFAULT_STATE["about"],
            DEFAULT_STATE["publicHeadline"],
            DEFAULT_STATE["publicSubheadline"],
            DEFAULT_STATE["bookingPanelLabel"],
            DEFAULT_STATE["confirmationNote"],
            DEFAULT_STATE["supportMessage"],
            public_slug,
            1,
            1,
            0,
            0,
            0,
            DEFAULT_REMINDER_LEAD_MINUTES,
            "pending",
            verification_method,
            "",
            timestamp,
            timestamp,
        ),
    )
    business_id = int(cursor.lastrowid)
    replace_services(connection, business_id, DEFAULT_STATE["services"])
    replace_schedule(connection, business_id, DEFAULT_STATE["schedule"])
    replace_portfolio(connection, business_id, DEFAULT_STATE["portfolio"])
    replace_team(connection, business_id, DEFAULT_STATE["team"])
    replace_reviews(connection, business_id, DEFAULT_STATE["reviews"])

    plan = get_plan(DEFAULT_STATE["billing"]["selectedPlan"])
    connection.execute(
        """
        INSERT INTO subscriptions (
            business_id, selected_plan, status, method, payer_name, payer_email, invoice_number,
            invoice_sent_to, last_payment_date, last_amount, next_billing_date, promo_label, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business_id,
            plan["id"],
            "pending",
            "",
            owner_name,
            email,
            "",
            email,
            "",
            plan["amount"],
            "",
            plan["promoLabel"],
            timestamp,
        ),
    )

    return session_token, build_state(connection, business_id)


def update_business(connection: sqlite3.Connection, business_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    current_state = build_state(connection, business_id)
    public_slug = unique_slug(
        connection,
        str(payload.get("publicSlug") or current_state["publicSlug"]).strip()
        or str(payload.get("businessName") or current_state["businessName"]),
        exclude_id=business_id,
    )
    settings = payload.get("settings") or current_state["settings"]

    connection.execute(
        """
        UPDATE businesses
        SET email = ?, business_name = ?, owner_name = ?, category = ?, city = ?, address = ?,
            whatsapp = ?, cover_tag = ?, cover_image = ?, about = ?, public_headline = ?,
            public_subheadline = ?, booking_panel_label = ?, confirmation_note = ?,
            support_message = ?, public_slug = ?, optional_email = ?, allow_home_service = ?,
            notify_booking_created_whatsapp = ?, notify_booking_updates_whatsapp = ?,
            notify_booking_reminders_whatsapp = ?, reminder_lead_minutes = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            str(payload.get("ownerEmail") or current_state["ownerEmail"]).strip().lower(),
            str(payload.get("businessName") or current_state["businessName"]).strip(),
            str(payload.get("ownerName") or current_state["ownerName"]).strip(),
            str(payload.get("category") or current_state["category"]).strip(),
            str(payload.get("city") or current_state["city"]).strip(),
            str(payload.get("address") or current_state["address"]).strip(),
            str(payload.get("whatsapp") or current_state["whatsapp"]).strip(),
            str(payload.get("coverTag") or current_state["coverTag"]).strip(),
            str(payload.get("coverImage") or current_state["coverImage"]).strip(),
            str(payload.get("about") or current_state["about"]).strip(),
            str(payload.get("publicHeadline") or current_state["publicHeadline"]).strip(),
            str(payload.get("publicSubheadline") or current_state["publicSubheadline"]).strip(),
            str(payload.get("bookingPanelLabel") or current_state["bookingPanelLabel"]).strip(),
            str(payload.get("confirmationNote") or current_state["confirmationNote"]).strip(),
            str(payload.get("supportMessage") or current_state["supportMessage"]).strip(),
            public_slug,
            1 if settings.get("optionalEmail", True) else 0,
            1 if settings.get("allowHomeService", True) else 0,
            1 if settings.get("notifyBookingCreatedWhatsapp", False) else 0,
            1 if settings.get("notifyBookingUpdatesWhatsapp", False) else 0,
            1 if settings.get("notifyBookingRemindersWhatsapp", False) else 0,
            normalize_reminder_lead_minutes(settings.get("reminderLeadMinutes")),
            utc_now(),
            business_id,
        ),
    )

    if isinstance(payload.get("services"), list):
        replace_services(connection, business_id, payload["services"])

    if isinstance(payload.get("schedule"), list):
        replace_schedule(connection, business_id, payload["schedule"])

    if isinstance(payload.get("portfolio"), list):
        replace_portfolio(connection, business_id, payload["portfolio"])

    if isinstance(payload.get("team"), list):
        replace_team(connection, business_id, payload["team"])

    if isinstance(payload.get("reviews"), list):
        replace_reviews(connection, business_id, payload["reviews"])

    refresh_future_booking_reminders(
        connection,
        business_id,
        normalize_reminder_lead_minutes(settings.get("reminderLeadMinutes")),
    )

    return build_state(connection, business_id)


def complete_checkout(connection: sqlite3.Connection, business_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    plan = get_plan(str(payload.get("selectedPlan") or "monthly"))
    method = str(payload.get("method") or "").strip()
    payer_name = str(payload.get("payerName") or "").strip()
    invoice_email = str(payload.get("invoiceEmail") or "").strip().lower()

    if not payer_name or not invoice_email or not method:
        raise ValueError("Plan, metodo y datos del pagador son obligatorios")

    invoice_number = build_invoice_number()
    payment_date = utc_now()
    next_billing_date = (datetime.now(UTC) + timedelta(days=plan["days"])).replace(microsecond=0).isoformat()

    connection.execute(
        "UPDATE businesses SET owner_name = ?, updated_at = ? WHERE id = ?",
        (payer_name, utc_now(), business_id),
    )

    save_subscription(
        connection,
        business_id,
        plan["id"],
        "verified",
        method,
        payer_name,
        invoice_email,
        invoice_number,
        invoice_email,
        payment_date,
        plan["amount"],
        next_billing_date,
        plan["promoLabel"],
        utc_now(),
    )

    connection.execute(
        """
        INSERT INTO billing_events (
            business_id, invoice_number, plan_id, amount, method, status, sent_to, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business_id,
            invoice_number,
            plan["id"],
            plan["amount"],
            method,
            "verified",
            invoice_email,
            payment_date,
        ),
    )

    return build_state(connection, business_id)


def create_booking(connection: sqlite3.Connection, payload: dict[str, Any]) -> None:
    requested_slug = str(payload.get("slug") or "").strip()
    if requested_slug:
        business = connection.execute(
            "SELECT * FROM businesses WHERE public_slug = ?",
            (requested_slug,),
        ).fetchone()
    else:
        business = connection.execute("SELECT * FROM businesses ORDER BY id DESC LIMIT 1").fetchone()

    if business is None:
        raise ValueError("No hay un negocio publico disponible")

    customer_name = str(payload.get("customerName") or "").strip()
    phone = str(payload.get("phone") or "").strip()
    if not customer_name or not phone:
        raise ValueError("Nombre y teléfono son obligatorios")

    schedule_fields = compute_booking_schedule_fields(payload, business)

    cursor = connection.execute(
        """
        INSERT INTO bookings (
            business_id, customer_name, phone, email, address, service_name, service_price,
            service_mode, day_label, slot_label, appointment_date, appointment_at,
            reminder_due_at, reminder_processed_at, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            business["id"],
            customer_name,
            phone,
            str(payload.get("email") or "").strip(),
            str(payload.get("address") or "").strip(),
            str(payload.get("serviceName") or "").strip(),
            str(payload.get("servicePrice") or "").strip(),
            str(payload.get("serviceMode") or "").strip(),
            schedule_fields["day_label"],
            str(payload.get("slotLabel") or "").strip(),
            schedule_fields["appointment_date"],
            schedule_fields["appointment_at"],
            schedule_fields["reminder_due_at"],
            "",
            "pending",
            utc_now(),
        ),
    )
    booking_id = int(cursor.lastrowid)
    booking = load_booking_for_business(connection, int(business["id"]), booking_id)
    if booking is not None:
        send_booking_notification_if_enabled(connection, business, booking, "booking_created")


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            send_json(
                self,
                HTTPStatus.OK,
                {
                    "ok": True,
                    "mode": db_mode(),
                    "database": connection_summary(),
                    "appTimezone": APP_TIMEZONE,
                    "verificationChannels": verification_channels(),
                    "whatsappMessagingConfigured": whatsapp_messaging_is_configured(),
                    "automaticRemindersEnabled": whatsapp_messaging_is_configured(),
                    "defaultReminderLeadMinutes": DEFAULT_REMINDER_LEAD_MINUTES,
                    "wompiConfigured": wompi_is_configured(),
                    "wompiWebhookReady": wompi_webhook_ready(),
                    "wompiEnvironment": get_wompi_environment(),
                },
            )
            return

        if parsed.path == "/api/payments/wompi/verify":
            query = parse_qs(parsed.query)
            transaction_id = (query.get("id") or query.get("transaction_id") or [""])[0].strip()
            reference = (query.get("reference") or [""])[0].strip()
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return
                    result = verify_wompi_payment(connection, business["id"], transaction_id, reference)
                    send_json(self, HTTPStatus.OK, {"ok": True, **result})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/business/me":
            with get_db() as connection:
                business = auth_business(self, connection)
                if business is None:
                    return
                send_json(self, HTTPStatus.OK, {"ok": True, "state": build_state(connection, business["id"])})
            return

        if parsed.path == "/api/bookings/me":
            with get_db() as connection:
                business = auth_business(self, connection)
                if business is None:
                    return
                send_json(
                    self,
                    HTTPStatus.OK,
                    {"ok": True, "bookings": load_recent_bookings(connection, business["id"])},
                )
            return

        if parsed.path == "/api/public/business":
            query = parse_qs(parsed.query)
            slug = (query.get("slug") or [""])[0]
            with get_db() as connection:
                if slug:
                    business = connection.execute(
                        "SELECT id FROM businesses WHERE public_slug = ?",
                        (slug,),
                    ).fetchone()
                else:
                    business = connection.execute("SELECT id FROM businesses ORDER BY id DESC LIMIT 1").fetchone()

                if business is None:
                    send_json(self, HTTPStatus.NOT_FOUND, {"ok": False, "error": "Negocio no encontrado"})
                    return

                state = build_public_state(build_state(connection, business["id"]))
                send_json(self, HTTPStatus.OK, {"ok": True, "state": state})
            return

        if parsed.path == "/":
            self.path = "/index.html"

        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        try:
            payload = parse_json(self)
        except ValueError as error:
            send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/auth/register":
            try:
                with get_db() as connection:
                    token, state = create_business(connection, payload)
                    send_json(self, HTTPStatus.CREATED, {"ok": True, "session": {"token": token}, "state": state})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/auth/login":
            email = str(payload.get("email") or "").strip().lower()
            password = str(payload.get("password") or "").strip()
            with get_db() as connection:
                business = connection.execute(
                    "SELECT * FROM businesses WHERE email = ?",
                    (email,),
                ).fetchone()
                if business is None or not verify_password(password, business["password_hash"]):
                    send_json(self, HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "Credenciales inválidas"})
                    return

                token = secrets.token_urlsafe(24)
                connection.execute(
                    "UPDATE businesses SET session_token = ?, updated_at = ? WHERE id = ?",
                    (token, utc_now(), business["id"]),
                )
                send_json(
                    self,
                    HTTPStatus.OK,
                    {"ok": True, "session": {"token": token}, "state": build_state(connection, business["id"])},
                )
            return

        if parsed.path == "/api/auth/verification/send":
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return
                    verification = send_verification_challenge(
                        connection,
                        business["id"],
                        payload.get("method"),
                    )
                    send_json(
                        self,
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "verification": verification,
                            "state": build_state(connection, business["id"]),
                        },
                    )
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/auth/verification/confirm":
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return
                    state = verify_account_challenge(connection, business["id"], str(payload.get("code") or ""))
                    send_json(self, HTTPStatus.OK, {"ok": True, "state": state})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/payments/wompi/webhook":
            try:
                with get_db() as connection:
                    result = process_wompi_event(connection, payload)
                    send_json(self, HTTPStatus.OK, result)
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/payments/wompi/prepare":
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return
                    if not require_verified_business(self, business):
                        return
                    payment = prepare_wompi_checkout(self, connection, business["id"], payload)
                    send_json(
                        self,
                        HTTPStatus.CREATED,
                        {
                            "ok": True,
                            "payment": payment,
                            "state": build_state(connection, business["id"]),
                        },
                    )
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/subscription/checkout":
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return
                    if not require_verified_business(self, business):
                        return
                    state = complete_checkout(connection, business["id"], payload)
                    send_json(self, HTTPStatus.OK, {"ok": True, "state": state})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/bookings/manage":
            try:
                with get_db() as connection:
                    business = auth_business(self, connection)
                    if business is None:
                        return

                    booking_id = int(payload.get("bookingId") or 0)
                    action = str(payload.get("action") or "").strip().lower()
                    if booking_id <= 0:
                        raise ValueError("Selecciona una reserva válida.")

                    if action == "confirm":
                        state = update_booking_status(connection, business, booking_id, "confirmed")
                    elif action == "pending":
                        state = update_booking_status(connection, business, booking_id, "pending")
                    elif action == "cancel":
                        state = update_booking_status(connection, business, booking_id, "cancelled")
                    elif action == "reminder":
                        state = send_booking_reminder(connection, business, booking_id)
                    else:
                        raise ValueError("La acción de la reserva no es válida.")

                    send_json(self, HTTPStatus.OK, {"ok": True, "state": state})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        if parsed.path == "/api/bookings/public":
            try:
                with get_db() as connection:
                    create_booking(connection, payload)
                    send_json(self, HTTPStatus.CREATED, {"ok": True})
            except ValueError as error:
                send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        send_json(self, HTTPStatus.NOT_FOUND, {"ok": False, "error": "Ruta no encontrada"})

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/business/me":
            send_json(self, HTTPStatus.NOT_FOUND, {"ok": False, "error": "Ruta no encontrada"})
            return

        try:
            payload = parse_json(self)
        except ValueError as error:
            send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})
            return

        try:
            with get_db() as connection:
                business = auth_business(self, connection)
                if business is None:
                    return
                state = update_business(connection, business["id"], payload)
                send_json(self, HTTPStatus.OK, {"ok": True, "state": state})
        except DatabaseIntegrityError:
            send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": "El correo o slug ya existen"})
        except ValueError as error:
            send_json(self, HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(error)})


def run() -> None:
    try:
        init_db()
    except RuntimeError as error:
        raise SystemExit(str(error)) from error
    reminder_thread = threading.Thread(target=reminder_worker_loop, daemon=True, name="reserveya-reminders")
    reminder_thread.start()
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f"ReserveYa disponible en http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    run()
