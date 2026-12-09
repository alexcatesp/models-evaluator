def invitar(emails):
    res = []
    for email in emails:
        email = email.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("email no válido")
        res.append(email)
    return res
