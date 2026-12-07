"""Lectura de CSV sencilla."""


def partir(linea: str, sep: str = ",") -> list[str]:
    campos, actual, entre_comillas = [], "", False
    for c in linea:
        if c == '"':
            entre_comillas = not entre_comillas
        elif c == sep and not entre_comillas:
            campos.append(actual)
            actual = ""
        else:
            actual += c
    campos.append(actual)
    return campos


def leer(texto: str, sep: str = ",") -> list[list[str]]:
    return [partir(l, sep) for l in texto.splitlines() if l]
