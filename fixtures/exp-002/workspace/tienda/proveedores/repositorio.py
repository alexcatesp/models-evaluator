from tienda.core.db import conexion


def listar_proveedores():
    return conexion().execute("SELECT * FROM proveedores").fetchall()


def buscar_proveedores(ident):
    return conexion().execute("SELECT * FROM proveedores WHERE id = ?", (ident,)).fetchone()
