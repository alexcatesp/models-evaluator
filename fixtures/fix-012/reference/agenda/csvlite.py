"""Lectura de CSV sencilla."""

import csv
import io


def leer(texto: str, sep: str = ",") -> list[list[str]]:
    return [fila for fila in csv.reader(io.StringIO(texto, newline=""), delimiter=sep) if fila]


def partir(linea: str, sep: str = ",") -> list[str]:
    filas = leer(linea, sep)
    return filas[0] if filas else [""]
