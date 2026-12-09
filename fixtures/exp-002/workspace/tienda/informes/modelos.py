from dataclasses import dataclass


@dataclass
class InformesRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"informes-{self.id}: {self.nombre}"
