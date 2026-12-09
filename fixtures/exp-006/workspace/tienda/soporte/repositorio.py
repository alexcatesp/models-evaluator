from tienda.core.db import conexion


def listar_soporte():
    return conexion().execute("SELECT * FROM soporte").fetchall()


def buscar_soporte(ident):
    return conexion().execute("SELECT * FROM soporte WHERE id = ?", (ident,)).fetchone()
