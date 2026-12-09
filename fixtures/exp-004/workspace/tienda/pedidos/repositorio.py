from tienda.core.db import conexion


def listar_pedidos():
    return conexion().execute("SELECT * FROM pedidos").fetchall()


def buscar_pedidos(ident):
    return conexion().execute("SELECT * FROM pedidos WHERE id = ?", (ident,)).fetchone()
