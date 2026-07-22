"""
Validación compartida de archivos subidos por el cliente.

Antes cada vista (orders, payments) reimplementaba a mano el mismo chequeo
de "extensión permitida" con listas ligeramente distintas — este helper
centraliza esa validación para que no se desincronicen.
"""

import os


def validate_upload(uploaded_file, allowed_extensions: set[str], max_size_bytes: int) -> str | None:
    """
    Valida extensión y tamaño de un archivo subido.
    Retorna un mensaje de error en español si es inválido, o None si es válido.
    """
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in allowed_extensions:
        formatos = ", ".join(sorted(e.lstrip(".").upper() for e in allowed_extensions))
        return f"Formato no permitido. Usa {formatos}."

    if uploaded_file.size > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        return f"El archivo no puede superar los {max_mb} MB."

    return None
