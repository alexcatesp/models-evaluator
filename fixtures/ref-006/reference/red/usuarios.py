from red import mensajes
from red.directorio import USUARIOS, nombre

__all__ = ["USUARIOS", "nombre", "bienvenida"]


def bienvenida(uid):
    return mensajes.formatear(uid, "hola")
