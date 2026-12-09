from dataclasses import dataclass


@dataclass
class MarketingRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"marketing-{self.id}: {self.nombre}"
