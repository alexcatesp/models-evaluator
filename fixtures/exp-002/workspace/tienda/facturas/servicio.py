from tienda.facturas import repositorio
from tienda.core.log import log


def resumen_facturas():
    filas = repositorio.listar_facturas()
    log.info("resumen de facturas: %s filas", len(filas))
    return {"total": len(filas)}
