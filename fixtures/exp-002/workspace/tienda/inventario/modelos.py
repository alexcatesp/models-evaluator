from dataclasses import dataclass


@dataclass
class InventarioRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"inventario-{self.id}: {self.nombre}"
