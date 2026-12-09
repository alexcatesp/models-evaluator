from dataclasses import dataclass


@dataclass
class ClientesRegistro:
    id: int
    nombre: str
    activo: bool = True

    def etiqueta(self) -> str:
        return f"clientes-{self.id}: {self.nombre}"
