from tienda.pedidos import repositorio
from tienda.core.log import log


def resumen_pedidos():
    filas = repositorio.listar_pedidos()
    log.info("resumen de pedidos: %s filas", len(filas))
    return {"total": len(filas)}
