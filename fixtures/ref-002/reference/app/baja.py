from app.emails import normalizar_email


def baja(email):
    return {"baja": normalizar_email(email)}
