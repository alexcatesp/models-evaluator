from tienda.precios import precio_con_iva as con_iva


def precio_libro(base):
    return con_iva(base, 0.04)
