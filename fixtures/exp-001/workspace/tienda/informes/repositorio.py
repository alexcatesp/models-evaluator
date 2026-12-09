from tienda.core.db import conexion


def listar_informes():
    return conexion().execute("SELECT * FROM informes").fetchall()


def buscar_informes(ident):
    return conexion().execute("SELECT * FROM informes WHERE id = ?", (ident,)).fetchone()
