from guardias.turnos import asignar


def test_reparto():
    disponibles = {
        "lunes-1": {"Marta", "Bruno", "Carmen"},
        "lunes-2": {"Bruno", "Carmen"},
        "martes-1": {"Marta", "Carmen", "Bruno"},
    }
    assert asignar(["lunes-1", "lunes-2", "martes-1"], disponibles) == {
        "lunes-1": "Bruno",
        "lunes-2": "Carmen",
        "martes-1": "Marta",
    }
