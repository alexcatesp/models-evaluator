from banco.modelo import Movimiento


def leer(texto):
    res = []
    for linea in texto.strip().splitlines():
        concepto, importe = linea.split(";")
        res.append(Movimiento(concepto, float(importe.replace(",", "."))))
    return res
