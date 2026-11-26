import json
import re
import unicodedata
from urllib.parse import urlencode


def get_applicant_phone(item):
    if not isinstance(item, dict):
        return ""
    phone = item.get("telefone") or item.get("telefone_whatsapp")
    if phone:
        return str(_first_value(phone)).strip()

    answers = item.get("respostas_formulario")
    if isinstance(answers, str):
        try:
            answers = json.loads(answers)
        except Exception:
            answers = None
    if not isinstance(answers, dict):
        return ""

    for key, value in answers.items():
        normalized_key = _normalize_key(key)
        is_phone_field = (
            "telefone" in normalized_key
            or "whatsapp" in normalized_key
            or "celular" in normalized_key
        )
        if is_phone_field and value:
            first = str(_first_value(value)).strip()
            if first:
                return first
    return ""


def build_whatsapp_url(item, message=""):
    phone = re.sub(r"\D", "", str(get_applicant_phone(item) or ""))
    while phone.startswith("0") and len(phone) in {11, 12}:
        phone = phone[1:]
    if phone.startswith("550") and len(phone) in {13, 14}:
        phone = "55" + phone[3:]
    if len(phone) in {10, 11}:
        phone = f"55{phone}"
    elif not (phone.startswith("55") and len(phone) in {12, 13}):
        raise ValueError(
            "O cadastro não contém um telefone/WhatsApp válido. "
            "Edite a ficha e informe o número com DDD."
        )

    query = {"phone": phone}
    if message:
        query["text"] = message
    return "https://web.whatsapp.com/send?" + urlencode(query)


def _first_value(value):
    if isinstance(value, (list, tuple)):
        return value[0] if value else ""
    return value


def _normalize_key(value):
    normalized = unicodedata.normalize("NFKD", str(value))
    normalized = "".join(
        char for char in normalized
        if not unicodedata.combining(char)
    ).casefold()
    return re.sub(r"[^a-z0-9]", "", normalized)
