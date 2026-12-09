from red import usuarios

BUZON = []


def formatear(uid, texto):
    return f"{usuarios.nombre(uid)}: {texto}"


def enviar(uid, texto):
    BUZON.append(formatear(uid, texto))
    return len(BUZON)
