from tienda import precios


def linea(nombre, base):
    return f"{nombre}: {precios.precio_con_iva(base):.2f} €"
