from tienda.inventario import repositorio
from tienda.core.log import log


def resumen_inventario():
    filas = repositorio.listar_inventario()
    log.info("resumen de inventario: %s filas", len(filas))
    return {"total": len(filas)}
