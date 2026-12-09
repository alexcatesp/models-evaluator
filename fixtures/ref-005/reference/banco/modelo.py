from dataclasses import dataclass


@dataclass
class Movimiento:
    concepto: str
    centimos: int
