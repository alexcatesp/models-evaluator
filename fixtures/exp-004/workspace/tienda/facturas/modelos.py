from dataclasses import dataclass


@dataclass
class FacturasRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"facturas-{self.id}: {self.nombre}"
