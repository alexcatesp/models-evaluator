from tienda.precios import precio_con_iva


def total(lineas):
    return round(sum(precio_con_iva(p) * n for p, n in lineas), 2)
