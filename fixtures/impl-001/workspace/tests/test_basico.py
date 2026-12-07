from datetime import date

from calendario import es_habil, sumar_dias_habiles


def test_fin_de_semana_no_es_habil():
    assert not es_habil(date(2026, 3, 7), set())  # sábado
    assert es_habil(date(2026, 3, 9), set())  # lunes


def test_sumar_salta_fin_de_semana():
    assert sumar_dias_habiles(date(2026, 3, 6), 1, set()) == date(2026, 3, 9)
