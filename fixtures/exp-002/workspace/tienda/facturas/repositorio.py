from tienda.core.db import conexion


def listar_facturas():
    return conexion().execute("SELECT * FROM facturas").fetchall()


def buscar_facturas(ident):
    return conexion().execute("SELECT * FROM facturas WHERE id = ?", (ident,)).fetchone()
