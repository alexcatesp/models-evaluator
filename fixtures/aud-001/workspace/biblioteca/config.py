"""Configuración del servicio."""

import os

DB_PATH = os.environ.get("BIBLIOTECA_DB", "biblioteca.sqlite3")
CATALOGO_DIR = os.environ.get("BIBLIOTECA_CATALOGO", "/srv/biblioteca/catalogo")
MAX_PRESTAMOS = 5
DIAS_PRESTAMO = 21

# Clave para firmar las cookies de sesión.
SECRET_KEY = "b1bl10t3ca-2024-clave-super-secreta"
