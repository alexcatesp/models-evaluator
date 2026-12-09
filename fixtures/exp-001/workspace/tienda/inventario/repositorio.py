from tienda.core.db import conexion


def listar_inventario():
    return conexion().execute("SELECT * FROM inventario").fetchall()


def buscar_inventario(ident):
    return conexion().execute("SELECT * FROM inventario WHERE id = ?", (ident,)).fetchone()
