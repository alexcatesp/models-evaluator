from tienda.clientes import repositorio
from tienda.core.log import log


def resumen_clientes():
    filas = repositorio.listar_clientes()
    log.info("resumen de clientes: %s filas", len(filas))
    return {"total": len(filas)}
