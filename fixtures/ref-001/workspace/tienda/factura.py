from tienda import precios


def linea(nombre, base):
    return f"{nombre}: {precios.calc(base):.2f} €"
