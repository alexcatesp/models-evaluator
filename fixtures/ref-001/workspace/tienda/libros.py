from tienda.precios import calc as con_iva


def precio_libro(base):
    return con_iva(base, 0.04)
