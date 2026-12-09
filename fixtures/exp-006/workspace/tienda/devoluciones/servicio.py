from tienda.devoluciones import repositorio
from tienda.core.log import log


def resumen_devoluciones():
    filas = repositorio.listar_devoluciones()
    log.info("resumen de devoluciones: %s filas", len(filas))
    return {"total": len(filas)}
