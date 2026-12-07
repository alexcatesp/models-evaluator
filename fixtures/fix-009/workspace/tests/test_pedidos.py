from almacen.pasarela import PasarelaFalsa
from almacen.pedidos import procesar
from almacen.stock import Stock


def test_pedido_cobrado():
    s = Stock({"A-1": 5})
    assert procesar({"id": "P1", "importe": 10.0, "lineas": [("A-1", 2)]}, s, PasarelaFalsa())
    assert s.disponible["A-1"] == 3
