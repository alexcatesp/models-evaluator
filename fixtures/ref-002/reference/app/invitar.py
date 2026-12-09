from app.emails import normalizar_email


def invitar(emails):
    return [normalizar_email(e) for e in emails]
