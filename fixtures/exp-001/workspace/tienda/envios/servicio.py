from tienda.envios import repositorio
from tienda.core.log import log


def resumen_envios():
    filas = repositorio.listar_envios()
    log.info("resumen de envios: %s filas", len(filas))
    return {"total": len(filas)}
