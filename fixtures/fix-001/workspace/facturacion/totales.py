"""Cálculo de totales de factura."""

from facturacion.importes import parse_importe


def base_imponible(lineas: list[dict]) -> float:
    """Suma precio * cantidad de cada línea. El precio viene como texto en formato español."""
    return round(sum(parse_importe(linea["precio"]) * linea.get("cantidad", 1) for linea in lineas), 2)


def total_factura(lineas: list[dict], iva_pct: float = 21.0) -> float:
    return round(base_imponible(lineas) * (1 + iva_pct / 100), 2)
