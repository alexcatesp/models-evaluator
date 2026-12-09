from tienda.catalogo import repositorio
from tienda.core.log import log


def resumen_catalogo():
    filas = repositorio.listar_catalogo()
    log.info("resumen de catalogo: %s filas", len(filas))
    return {"total": len(filas)}
