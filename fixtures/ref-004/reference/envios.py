from dataclasses import dataclass


@dataclass(frozen=True)
class Tipo:
    etiqueta: str
    fijo: float
    por_kg: float
    dias: int


TIPOS = {
    "normal": Tipo("Envío normal", 4, 0.5, 4),
    "urgente": Tipo("Envío urgente", 9, 1.0, 1),
    "recogida": Tipo("Recogida en tienda", 0, 0, 0),
}


def _tipo(nombre):
    if nombre not in TIPOS:
        raise ValueError(nombre)
    return TIPOS[nombre]


def coste(tipo, kg):
    t = _tipo(tipo)
    return t.fijo + t.por_kg * kg


def plazo(tipo):
    return _tipo(tipo).dias
