class FaltaDato(KeyError):
    def __init__(self, ruta: str):
        super().__init__(ruta)
        self.ruta = ruta


def rellenar(plantilla: str, datos: dict) -> str:
    raise NotImplementedError
