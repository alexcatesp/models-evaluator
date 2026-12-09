from tienda.precios import calc


def total(lineas):
    return round(sum(calc(p) * n for p, n in lineas), 2)
