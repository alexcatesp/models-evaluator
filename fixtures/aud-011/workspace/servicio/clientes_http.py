"""Cliente del servicio externo de tarifas."""

import requests

BASE = "https://tarifas.interno.example"


def obtener_tarifa(codigo: str) -> dict:
    while True:
        try:
            r = requests.get(f"{BASE}/tarifas/{codigo}")
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            continue
