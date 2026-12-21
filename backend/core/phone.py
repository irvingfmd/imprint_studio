"""Normalización de teléfonos mexicanos a formato E.164 (+52XXXXXXXXXX)."""
import re


def normalize_mx_phone(value: str) -> str:
    """Acepta 10 dígitos (con espacios, guiones o paréntesis) y devuelve +52 + 10 dígitos.

    También acepta el número ya con 52 o con el 521 anterior de celulares.
    Lanza ValueError con un mensaje listo para mostrar si no cuadra.
    """
    digits = re.sub(r"\D", "", value)
    if len(digits) == 13 and digits.startswith("521"):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("52"):
        digits = digits[2:]
    if len(digits) != 10:
        raise ValueError("El teléfono debe tener 10 dígitos. Ejemplo: 9611234567 (el +52 se agrega solo).")
    return f"+52{digits}"


def format_mx_phone(value: str) -> str:
    """Muestra un teléfono mexicano como "961 262 9602"; si no cuadra, lo regresa tal cual."""
    try:
        digits = normalize_mx_phone(value)[3:]
    except ValueError:
        return value
    return f"{digits[:3]} {digits[3:6]} {digits[6:]}"
