from tienda.soporte import repositorio
from tienda.core.log import log


def resumen_soporte():
    filas = repositorio.listar_soporte()
    log.info("resumen de soporte: %s filas", len(filas))
    return {"total": len(filas)}
