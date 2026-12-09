from dataclasses import dataclass


@dataclass
class ProveedoresRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"proveedores-{self.id}: {self.nombre}"
