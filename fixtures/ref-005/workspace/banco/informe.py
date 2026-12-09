def saldo(movs):
    return sum(m.importe for m in movs)


def texto(movs):
    return f"Saldo: {saldo(movs):.2f} €"
