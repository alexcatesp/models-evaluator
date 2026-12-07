"""Descarga de los PDF del catálogo."""

import os

from biblioteca.config import CATALOGO_DIR


def leer_pdf(nombre: str) -> bytes:
    """Devuelve el PDF del catálogo cuyo nombre pide el usuario en la URL."""
    ruta = os.path.join(CATALOGO_DIR, nombre)
    with open(ruta, "rb") as f:
        return f.read()


def listar_pdfs() -> list[str]:
    return sorted(n for n in os.listdir(CATALOGO_DIR) if n.endswith(".pdf"))
