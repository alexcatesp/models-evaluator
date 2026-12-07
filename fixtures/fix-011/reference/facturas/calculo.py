"""Cálculo de importes de factura."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def _d(x) -> Decimal:
    return Decimal(str(x))


def _linea(cantidad, precio, descuento=0.0) -> Decimal:
    return (_d(cantidad) * _d(precio) * (1 - _d(descuento))).quantize(CENT, ROUND_HALF_UP)


def importe_linea(cantidad: float, precio: float, descuento: float = 0.0) -> float:
    return float(_linea(cantidad, precio, descuento))


def totales(lineas: list[dict], tipo_iva: float = 0.21) -> dict[str, float]:
    base = sum((_linea(l["cantidad"], l["precio"], l.get("descuento", 0.0)) for l in lineas), Decimal(0))
    iva = (base * _d(tipo_iva)).quantize(CENT, ROUND_HALF_UP)
    return {"base": float(base), "iva": float(iva), "total": float(base + iva)}
