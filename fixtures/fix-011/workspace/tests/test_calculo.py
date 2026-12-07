from facturas.calculo import totales


def test_simple():
    assert totales([{"cantidad": 2, "precio": 10.0}]) == {"base": 20.0, "iva": 4.2, "total": 24.2}
