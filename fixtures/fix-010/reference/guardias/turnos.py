"""Reparto de guardias del profesorado."""


def asignar(guardias: list[str], disponibles: dict[str, set[str]]) -> dict[str, str]:
    """Asigna cada guardia, en el orden dado, a una persona disponible: la que menos guardias lleve y, si
    empatan, la primera en orden alfabético. Misma entrada, mismo resultado."""
    carga: dict[str, int] = {}
    resultado = {}
    for g in guardias:
        elegido = min(disponibles[g], key=lambda p: (carga.get(p, 0), p))
        resultado[g] = elegido
        carga[elegido] = carga.get(elegido, 0) + 1
    return resultado
