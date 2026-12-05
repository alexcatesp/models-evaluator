"""Lectura de importes escritos en formato español."""

_SIMBOLOS = ("EUR", "eur", "€")


def parse_importe(texto: str) -> float:
    """Convierte un importe en formato español ('1.234,56 €', '-15,50 EUR', '12') a float."""
    limpio = texto.strip()
    for simbolo in _SIMBOLOS:
        limpio = limpio.replace(simbolo, "")
    limpio = limpio.replace(" ", "")
    negativo = limpio.startswith("-")
    limpio = limpio.lstrip("-")
    entero, _, decimales = limpio.partition(",")
    entero = entero.replace(".", "")  # separador de miles
    valor = float(f"{entero}.{decimales}") if decimales else float(entero)
    return -valor if negativo else valor


def formatea_importe(valor: float) -> str:
    """Formatea un float como importe español con dos decimales: 1234.5 -> '1.234,50 €'."""
    signo = "-" if valor < 0 else ""
    entero, decimales = f"{abs(valor):.2f}".split(".")
    grupos = []
    while len(entero) > 3:
        grupos.insert(0, entero[-3:])
        entero = entero[:-3]
    grupos.insert(0, entero)
    return f"{signo}{'.'.join(grupos)},{decimales} €"
