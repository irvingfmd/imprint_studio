"""Pruebas de normalize_mx_phone."""
import pytest

from core.phone import normalize_mx_phone


@pytest.mark.parametrize(
    "entrada",
    ["9611234567", "961 123 4567", "(961) 123-4567", "529611234567", "+529611234567", "+5219611234567"],
)
def test_normaliza_a_52_mas_10_digitos(entrada: str) -> None:
    assert normalize_mx_phone(entrada) == "+529611234567"


@pytest.mark.parametrize("entrada", ["", "96112", "96112345678", "abc"])
def test_rechaza_numeros_que_no_son_de_10_digitos(entrada: str) -> None:
    with pytest.raises(ValueError, match="10 dígitos"):
        normalize_mx_phone(entrada)


def test_format_mx_phone() -> None:
    from core.phone import format_mx_phone

    assert format_mx_phone("+529612629602") == "961 262 9602"
    assert format_mx_phone("961-262-9602") == "961 262 9602"
    assert format_mx_phone("123") == "123"  # no cuadra: se muestra tal cual
