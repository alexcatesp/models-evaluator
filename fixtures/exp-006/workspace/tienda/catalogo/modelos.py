from dataclasses import dataclass


@dataclass
class CatalogoRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"catalogo-{self.id}: {self.nombre}"
