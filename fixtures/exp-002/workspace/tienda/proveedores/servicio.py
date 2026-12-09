from tienda.proveedores import repositorio
from tienda.core.log import log


def resumen_proveedores():
    filas = repositorio.listar_proveedores()
    log.info("resumen de proveedores: %s filas", len(filas))
    return {"total": len(filas)}
