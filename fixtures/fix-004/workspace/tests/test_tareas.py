from pendientes.tareas import nueva_tarea


def test_titulo():
    assert nueva_tarea("Comprar pan").titulo == "Comprar pan"
