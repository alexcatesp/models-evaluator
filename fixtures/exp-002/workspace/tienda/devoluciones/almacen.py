from tienda.core.db import conexion


class Almacen:
    prefijo = "rma"
    nombre = "solicitudes"

    def anotar(self, datos):
        conexion().execute(f"INSERT INTO {self.prefijo}_{self.nombre} (email) VALUES (?)", (datos["email"],))
