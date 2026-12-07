"""Adaptador de tipos de cambio. Ver README.md."""

from datetime import date, datetime


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def parsear(texto: str) -> list[dict]:
    lineas = [ln.strip() for ln in texto.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lineas:
        return []
    monedas = [m.strip() for m in lineas[0].split(";")[1:]]
    por_fecha: dict[date, dict[str, float]] = {}
    for ln in lineas[1:]:
        celdas = [c.strip() for c in ln.split(";")]
        fecha = datetime.strptime(celdas[0], "%d/%m/%Y").date()
        valores = {}
        for mon, celda in zip(monedas, celdas[1:], strict=False):
            if celda in ("", "N/D"):
                continue
            v = _num(celda)
            if v <= 0:
                raise ValueError(f"valor no positivo para {mon} el {fecha.isoformat()}")
            valores[mon] = v
        por_fecha[fecha] = valores
    return [
        {"fecha": f, "moneda": m, "valor": v}
        for f in sorted(por_fecha)
        for m, v in sorted(por_fecha[f].items())
    ]
