from contador import Contador


class Web:
    def __init__(self, contador=None):
        self.contador = contador or Contador()

    def servir(self, pagina):
        return f"{pagina} ({self.contador.registrar(pagina)})"

    def portada(self):
        return self.contador.mas_vistas(2)
