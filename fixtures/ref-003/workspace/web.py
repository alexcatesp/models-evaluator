import contador


def servir(pagina):
    n = contador.registrar(pagina)
    return f"{pagina} ({n})"


def portada():
    return contador.mas_vistas(2)
