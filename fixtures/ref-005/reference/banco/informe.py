def saldo(movs):
    return sum(m.centimos for m in movs)


def texto(movs):
    total = saldo(movs)
    signo = "-" if total < 0 else ""
    euros, cts = divmod(abs(total), 100)
    return f"Saldo: {signo}{euros}.{cts:02d} €"
