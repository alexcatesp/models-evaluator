"""Procesa un pedido: reserva el stock, cobra y confirma. Si algo falla, el stock queda como estaba."""

from almacen.errores import PagoRechazado


def _liberar(stock, reservas):
    for sku, n in reservas:
        stock.liberar(sku, n)


def procesar(pedido: dict, stock, pasarela) -> bool:
    """Devuelve True si se cobra, False si se rechaza el pago. Propaga SinStock."""
    reservas = []
    cobrado = False
    try:
        for sku, n in pedido["lineas"]:
            stock.reservar(sku, n)
            reservas.append((sku, n))
        pasarela.cobrar(pedido["id"], pedido["importe"])
        cobrado = True
        for sku, n in reservas:
            stock.confirmar(sku, n)
        return True
    except PagoRechazado:
        _liberar(stock, reservas)
        return False
    finally:
        if not cobrado:
            _liberar(stock, reservas)
