from dataclasses import dataclass


@dataclass
class PagosRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"pagos-{self.id}: {self.nombre}"
