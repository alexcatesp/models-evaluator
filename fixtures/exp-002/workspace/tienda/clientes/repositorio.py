from tienda.core.db import conexion


def listar_clientes():
    return conexion().execute("SELECT * FROM clientes").fetchall()


def buscar_clientes(ident):
    return conexion().execute("SELECT * FROM clientes WHERE id = ?", (ident,)).fetchone()
