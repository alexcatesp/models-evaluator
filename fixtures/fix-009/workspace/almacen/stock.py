"""Stock con reservas: lo reservado no está disponible hasta que se libera o se confirma."""

from almacen.errores import SinStock


class Stock:
    def __init__(self, inicial: dict[str, int]):
        self.disponible = dict(inicial)
        self.reservado: dict[str, int] = {}

    def reservar(self, sku: str, n: int) -> None:
        if self.disponible.get(sku, 0) < n:
            raise SinStock(sku)
        self.disponible[sku] -= n
        self.reservado[sku] = self.reservado.get(sku, 0) + n

    def liberar(self, sku: str, n: int) -> None:
        self.reservado[sku] -= n
        self.disponible[sku] += n

    def confirmar(self, sku: str, n: int) -> None:
        self.reservado[sku] -= n
