"""Informe de inventario: unidades en almacén = disponibles + reservadas."""


def unidades(stock, sku: str) -> int:
    return stock.disponible.get(sku, 0) + stock.reservado.get(sku, 0)
