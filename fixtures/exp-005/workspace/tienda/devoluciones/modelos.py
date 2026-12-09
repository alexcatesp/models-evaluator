from dataclasses import dataclass


@dataclass
class DevolucionesRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"devoluciones-{self.id}: {self.nombre}"
