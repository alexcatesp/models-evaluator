def baja(email):
    email = email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("email no válido")
    return {"baja": email}
