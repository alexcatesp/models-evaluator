from dataclasses import dataclass


@dataclass
class SoporteRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"soporte-{self.id}: {self.nombre}"
