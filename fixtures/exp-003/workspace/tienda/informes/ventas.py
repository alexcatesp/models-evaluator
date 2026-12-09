from tienda.core.utilidades import sumar_lineas


def generar(datos):
    return {"total": sumar_lineas(datos.get("lineas", []))}
