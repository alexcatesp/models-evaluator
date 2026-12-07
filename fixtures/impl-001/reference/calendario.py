"""Días hábiles. Ver la especificación en README.md."""

from datetime import date, timedelta


def es_habil(dia: date, festivos: set[date]) -> bool:
    return dia.weekday() < 5 and dia not in festivos


def dias_habiles_entre(inicio: date, fin: date, festivos: set[date]) -> int:
    n, d = 0, inicio
    while d < fin:
        d += timedelta(days=1)
        n += es_habil(d, festivos)
    return n


def sumar_dias_habiles(desde: date, n: int, festivos: set[date]) -> date:
    if n < 0:
        raise ValueError("n negativo")
    d = desde
    if n == 0:
        while not es_habil(d, festivos):
            d += timedelta(days=1)
        return d
    while n:
        d += timedelta(days=1)
        if es_habil(d, festivos):
            n -= 1
    return d


def vencimiento(desde: date, plazo: int, festivos: set[date]) -> date:
    if plazo < 0:
        raise ValueError("plazo negativo")
    d = desde
    if plazo == 0:
        while not es_habil(d, festivos) or d.month == 8:
            d += timedelta(days=1)
        return d
    while plazo:
        d += timedelta(days=1)
        if d.month != 8 and es_habil(d, festivos):
            plazo -= 1
    return d
