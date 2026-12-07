"""Pasarela de pago (en producción, el proveedor externo)."""

from almacen.errores import PagoRechazado


class PasarelaFalsa:
    def __init__(self, rechazar: set[str] | None = None):
        self.rechazar = rechazar or set()
        self.cobros: list[tuple[str, float]] = []

    def cobrar(self, pedido_id: str, importe: float) -> None:
        if pedido_id in self.rechazar:
            raise PagoRechazado(pedido_id)
        self.cobros.append((pedido_id, importe))
