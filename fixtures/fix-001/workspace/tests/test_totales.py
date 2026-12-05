from facturacion.importes import formatea_importe
from facturacion.totales import base_imponible, total_factura


def test_base_simple():
    assert base_imponible([{"precio": "10,50 €", "cantidad": 2}, {"precio": "4 €"}]) == 25.0


def test_total_con_iva():
    assert total_factura([{"precio": "100 €"}]) == 121.0


def test_formatea():
    assert formatea_importe(1234.5) == "1.234,50 €"
