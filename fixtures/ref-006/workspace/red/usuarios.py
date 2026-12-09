from red import mensajes

USUARIOS = {1: "ana", 2: "leo"}


def nombre(uid):
    return USUARIOS[uid]


def bienvenida(uid):
    return mensajes.formatear(uid, "hola")
