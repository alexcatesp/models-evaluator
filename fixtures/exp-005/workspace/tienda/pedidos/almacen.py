from tienda.core.db import conexion

TABLA = "ordenes_venta"


def guardar(datos):
    conexion().execute(f"INSERT INTO {TABLA} (email, importe) VALUES (?, ?)", (datos["email"], datos["importe"]))
