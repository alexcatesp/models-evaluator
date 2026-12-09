from app.emails import normalizar_email


def alta(email):
    return {"alta": normalizar_email(email)}
