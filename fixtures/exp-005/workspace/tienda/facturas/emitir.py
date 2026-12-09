from tienda.core.precios import total_antiguo


def emitir(lineas):
    return {"total": total_antiguo(lineas)}
