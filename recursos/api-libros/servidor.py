"""API de libros con la biblioteca estándar de Python. No necesita instalar nada.

    python3 servidor.py            # escucha en http://localhost:8000
    python3 servidor.py 8001       # escucha en http://localhost:8001
    PUERTO=8001 python3 servidor.py

Estado actual: funcionan GET /libros, GET /libros/<id>, HEAD, POST /libros,
PUT /libros/<id> (405) y OPTIONS/CORS, con ETag, Cache-Control y 304. El resto
está sin implementar (TODO).
"""

import hashlib
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUERTO = 8000

LIBROS = [
    {"id": 1, "titulo": "El Quijote", "autor": "Miguel de Cervantes", "anio": 1605},
    {"id": 2, "titulo": "Rayuela", "autor": "Julio Cortázar", "anio": 1963},
    {"id": 3, "titulo": "La colmena", "autor": "Camilo José Cela", "anio": 1951},
]

CAMPOS_OBLIGATORIOS = ("titulo", "autor")
ORIGEN_PERMITIDO = "http://localhost:5500"


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "ApiLibros/0.1"

    def responder(self, codigo, cuerpo=None, cabeceras=None):
        datos = b"" if cuerpo is None else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        if datos:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        if codigo not in (204, 304):
            self.send_header("Content-Length", str(len(datos)))
        cabeceras = dict(cabeceras or {})
        origen = self.headers.get("Origin")
        if origen:
            cabeceras["Vary"] = "Origin"
            if origen == ORIGEN_PERMITIDO:
                cabeceras["Access-Control-Allow-Origin"] = ORIGEN_PERMITIDO
        for nombre, valor in cabeceras.items():
            self.send_header(nombre, valor)
        self.end_headers()
        if datos and self.command != "HEAD" and codigo not in (204, 304):
            self.wfile.write(datos)

    def leer_json(self):
        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if longitud <= 0:
                return None
            return json.loads(self.rfile.read(longitud).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    def descartar_cuerpo(self):
        try:
            longitud = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return
        if longitud > 0:
            self.rfile.read(longitud)

    def calcular_etag(self, cuerpo):
        datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        return '"' + hashlib.sha256(datos).hexdigest() + '"'

    def if_none_match_coincide(self, etag):
        cabecera = self.headers.get("If-None-Match")
        if not cabecera:
            return False
        for valor in cabecera.split(","):
            valor = valor.strip()
            if valor == "*" or valor == etag:
                return True
            if valor.startswith("W/") and valor[2:] == etag:
                return True
        return False

    def responder_lectura(self, cuerpo):
        etag = self.calcular_etag(cuerpo)
        cabeceras = {"ETag": etag, "Cache-Control": "max-age=60"}
        if self.if_none_match_coincide(etag):
            return self.responder(304, None, cabeceras)
        return self.responder(200, cuerpo, cabeceras)

    def do_GET(self):
        ruta = self.path.split("?", 1)[0]
        if ruta == "/libros":
            return self.responder_lectura(LIBROS)
        if ruta.startswith("/libros/"):
            try:
                id_libro = int(ruta.rsplit("/", 1)[-1])
            except ValueError:
                return self.responder(404, {"error": "No encontrado"})
            libro = next((libro for libro in LIBROS if libro["id"] == id_libro), None)
            if libro is not None:
                return self.responder_lectura(libro)
        return self.responder(404, {"error": "No encontrado"})

    def do_HEAD(self):
        return self.do_GET()

    def do_POST(self):
        datos = self.leer_json()
        ruta = self.path.split("?", 1)[0]
        if ruta != "/libros":
            return self.responder(404, {"error": "No encontrado"})

        if not isinstance(datos, dict):
            return self.responder(400, {"error": "El cuerpo debe ser un objeto JSON válido"})

        faltan = [campo for campo in CAMPOS_OBLIGATORIOS if datos.get(campo) in (None, "")]
        if faltan:
            return self.responder(400, {"error": "Faltan datos: " + ", ".join(faltan)})

        libro = {
            "id": max((libro["id"] for libro in LIBROS), default=0) + 1,
            "titulo": datos["titulo"],
            "autor": datos["autor"],
        }
        if "anio" in datos:
            libro["anio"] = datos["anio"]
        LIBROS.append(libro)
        return self.responder(201, libro, {"Location": f"/libros/{libro['id']}"})

    def do_PUT(self):
        self.descartar_cuerpo()
        ruta = self.path.split("?", 1)[0]
        if ruta == "/libros":
            return self.responder(
                405,
                {"error": "Método no permitido"},
                {"Allow": "GET, POST"},
            )
        if ruta.startswith("/libros/"):
            try:
                int(ruta.rsplit("/", 1)[-1])
            except ValueError:
                return self.responder(404, {"error": "No encontrado"})
            return self.responder(
                405,
                {"error": "Método no permitido"},
                {"Allow": "GET"},
            )
        return self.responder(404, {"error": "No encontrado"})

    def do_OPTIONS(self):
        self.descartar_cuerpo()
        ruta = self.path.split("?", 1)[0]
        if ruta != "/libros":
            if not ruta.startswith("/libros/"):
                return self.responder(404, {"error": "No encontrado"})
            try:
                int(ruta.rsplit("/", 1)[-1])
            except ValueError:
                return self.responder(404, {"error": "No encontrado"})

        cabeceras = {}
        if self.headers.get("Origin") == ORIGEN_PERMITIDO:
            cabeceras = {
                "Access-Control-Allow-Origin": ORIGEN_PERMITIDO,
                "Access-Control-Allow-Methods": "GET, HEAD, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, If-None-Match",
                "Access-Control-Max-Age": "600",
            }
        return self.responder(204, None, cabeceras)

    # TODO: do_DELETE → DELETE /libros/<id>: 204 si se borra, 404 si no existe


def puerto_elegido():
    """Puerto de escucha: argumento de línea de órdenes, variable PUERTO o 8000."""
    if len(sys.argv) > 1:
        return int(sys.argv[1])
    return int(os.environ.get("PUERTO", PUERTO))


if __name__ == "__main__":
    puerto = puerto_elegido()
    try:
        servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Manejador)
    except OSError as error:
        sys.exit(
            f"No se pudo abrir el puerto {puerto} ({error.strerror}).\n"
            f"Puede que ya haya otro programa usándolo; prueba con otro:\n"
            f"    python3 servidor.py {puerto + 1}"
        )
    print(f"API escuchando en http://localhost:{puerto}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
