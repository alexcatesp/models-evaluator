from tienda.core.db import conexion


def listar_catalogo():
    return conexion().execute("SELECT * FROM catalogo").fetchall()


def buscar_catalogo(ident):
    return conexion().execute("SELECT * FROM catalogo WHERE id = ?", (ident,)).fetchone()
