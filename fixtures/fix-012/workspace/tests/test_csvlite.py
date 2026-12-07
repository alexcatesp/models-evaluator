from agenda.csvlite import leer, partir


def test_basico():
    assert partir("a,b,c") == ["a", "b", "c"]
    assert leer("a,b\nc,d\n") == [["a", "b"], ["c", "d"]]


def test_coma_entre_comillas():
    assert partir('"Pérez, Ana",612000000') == ["Pérez, Ana", "612000000"]
