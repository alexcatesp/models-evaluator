from tienda.core.correo import notificar
from tienda.devoluciones.almacen import Almacen


def registrar(datos):
    Almacen().anotar(datos)
    notificar(datos["email"], "Devolución registrada", "La revisaremos")
    return {"ok": True}
