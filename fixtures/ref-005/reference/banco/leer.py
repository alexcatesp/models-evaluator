from decimal import Decimal

from banco.modelo import Movimiento


def leer(texto):
    res = []
    for linea in texto.strip().splitlines():
        concepto, importe = linea.split(";")
        res.append(Movimiento(concepto, int(Decimal(importe.strip().replace(",", ".")) * 100)))
    return res
