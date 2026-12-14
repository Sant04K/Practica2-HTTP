#!/usr/bin/env python3
"""Consulta la temperatura actual en Open-Meteo.

Uso:
    python3 consulta_tiempo.py

Códigos de salida:
    0  Todo correcto.
    1  Error de red o tiempo de espera agotado.
    2  El servidor respondió con un código distinto de 200.
    3  La respuesta no es JSON válido o no contiene la temperatura esperada.
"""

import json
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

LOCALIDAD = "Madrid"
LATITUD = 40.39599
LONGITUD = -3.6793447
TIEMPO_ESPERA = 10  # segundos

URL = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(
    {
        "latitude": LATITUD,
        "longitude": LONGITUD,
        "current": "temperature_2m",
        "timezone": "auto",
    }
)


def extraer_temperatura(datos):
    """Devuelve (temperatura, unidad) o lanza ValueError si faltan datos."""
    if not isinstance(datos, dict):
        raise ValueError("la respuesta no es un objeto JSON")

    actual = datos.get("current")
    if not isinstance(actual, dict):
        raise ValueError("falta el objeto 'current'")

    temperatura = actual.get("temperature_2m")
    if not isinstance(temperatura, (int, float)) or isinstance(temperatura, bool):
        raise ValueError("falta 'current.temperature_2m' o no es numérico")

    unidad = "°C"
    unidades = datos.get("current_units")
    if isinstance(unidades, dict) and isinstance(unidades.get("temperature_2m"), str):
        unidad = unidades["temperature_2m"]

    return temperatura, unidad


def consultar():
    try:
        with urllib.request.urlopen(URL, timeout=TIEMPO_ESPERA) as respuesta:
            if respuesta.status != 200:
                print(
                    f"Error: el servidor respondió con código {respuesta.status}.",
                    file=sys.stderr,
                )
                return 2
            datos = json.load(respuesta)
    except urllib.error.HTTPError as error:
        print(
            f"Error: el servidor respondió con código {error.code}.",
            file=sys.stderr,
        )
        return 2
    except urllib.error.URLError as error:
        if isinstance(error.reason, (TimeoutError, socket.timeout)):
            print("Error: tiempo de espera agotado.", file=sys.stderr)
        else:
            print(f"Error de red: {error.reason}", file=sys.stderr)
        return 1
    except (TimeoutError, socket.timeout):
        print("Error: tiempo de espera agotado.", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"Error: respuesta JSON inválida ({error}).", file=sys.stderr)
        return 3

    try:
        temperatura, unidad = extraer_temperatura(datos)
    except ValueError as error:
        print(f"Error: {error}.", file=sys.stderr)
        return 3

    print(f"Temperatura actual en {LOCALIDAD}: {temperatura} {unidad}")
    return 0


if __name__ == "__main__":
    sys.exit(consultar())
