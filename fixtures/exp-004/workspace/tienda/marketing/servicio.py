from tienda.marketing import repositorio
from tienda.core.log import log


def resumen_marketing():
    filas = repositorio.listar_marketing()
    log.info("resumen de marketing: %s filas", len(filas))
    return {"total": len(filas)}
