from dataclasses import dataclass


@dataclass
class EnviosRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"envios-{self.id}: {self.nombre}"
