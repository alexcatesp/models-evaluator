import sqlite3

from tienda.core.ajustes import ajuste


def conexion():
    return sqlite3.connect(ajuste("DB_RUTA"))
