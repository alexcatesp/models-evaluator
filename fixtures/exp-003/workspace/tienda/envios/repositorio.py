from tienda.core.db import conexion


def listar_envios():
    return conexion().execute("SELECT * FROM envios").fetchall()


def buscar_envios(ident):
    return conexion().execute("SELECT * FROM envios WHERE id = ?", (ident,)).fetchone()
