from tienda.pagos import repositorio
from tienda.core.log import log


def resumen_pagos():
    filas = repositorio.listar_pagos()
    log.info("resumen de pagos: %s filas", len(filas))
    return {"total": len(filas)}
