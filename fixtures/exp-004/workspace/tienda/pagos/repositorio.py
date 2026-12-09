from tienda.core.db import conexion


def listar_pagos():
    return conexion().execute("SELECT * FROM pagos").fetchall()


def buscar_pagos(ident):
    return conexion().execute("SELECT * FROM pagos WHERE id = ?", (ident,)).fetchone()
