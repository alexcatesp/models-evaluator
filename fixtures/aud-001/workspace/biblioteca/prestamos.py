"""Reglas de préstamo."""

from datetime import date, timedelta

from biblioteca import db
from biblioteca.config import DIAS_PRESTAMO, MAX_PRESTAMOS


def puede_prestar(conn, usuario_id: int) -> bool:
    return db.prestamos_activos(conn, usuario_id) < MAX_PRESTAMOS


def fecha_devolucion(desde: date) -> date:
    return desde + timedelta(days=DIAS_PRESTAMO)
