from red.directorio import nombre

BUZON = []


def formatear(uid, texto):
    return f"{nombre(uid)}: {texto}"


def enviar(uid, texto):
    BUZON.append(formatear(uid, texto))
    return len(BUZON)
