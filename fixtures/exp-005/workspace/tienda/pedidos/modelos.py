from dataclasses import dataclass


@dataclass
class PedidosRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"pedidos-{self.id}: {self.nombre}"
