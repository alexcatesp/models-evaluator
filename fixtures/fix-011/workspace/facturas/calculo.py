"""Cálculo de importes de factura."""


def importe_linea(cantidad: float, precio: float, descuento: float = 0.0) -> float:
    return round(cantidad * precio * (1 - descuento), 2)


def totales(lineas: list[dict], tipo_iva: float = 0.21) -> dict[str, float]:
    base = round(sum(l["cantidad"] * l["precio"] * (1 - l.get("descuento", 0.0)) for l in lineas), 2)
    iva = round(base * tipo_iva, 2)
    return {"base": base, "iva": iva, "total": round(base + iva, 2)}
