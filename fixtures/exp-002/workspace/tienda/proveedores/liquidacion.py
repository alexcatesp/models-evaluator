from tienda.core import precios


def liquidar(lineas):
    return precios.total_antiguo(lineas)
