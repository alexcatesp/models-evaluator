from tienda.core.db import conexion


def listar_marketing():
    return conexion().execute("SELECT * FROM marketing").fetchall()


def buscar_marketing(ident):
    return conexion().execute("SELECT * FROM marketing WHERE id = ?", (ident,)).fetchone()
