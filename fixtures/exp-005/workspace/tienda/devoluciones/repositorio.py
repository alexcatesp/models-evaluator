from tienda.core.db import conexion


def listar_devoluciones():
    return conexion().execute("SELECT * FROM devoluciones").fetchall()


def buscar_devoluciones(ident):
    return conexion().execute("SELECT * FROM devoluciones WHERE id = ?", (ident,)).fetchone()
