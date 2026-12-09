def repartir(centimos, personas):
    base, resto = divmod(centimos, personas)
    return [base + 1] * resto + [base] * (personas - resto)
