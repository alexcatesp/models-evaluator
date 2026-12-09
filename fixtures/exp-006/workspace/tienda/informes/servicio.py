from tienda.informes import repositorio
from tienda.core.log import log


def resumen_informes():
    filas = repositorio.listar_informes()
    log.info("resumen de informes: %s filas", len(filas))
    return {"total": len(filas)}
