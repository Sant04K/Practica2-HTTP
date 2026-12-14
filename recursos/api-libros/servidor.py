"""API de libros con la biblioteca estándar de Python. No necesita instalar nada.

    python3 servidor.py            # escucha en http://localhost:8000
    python3 servidor.py 8001       # escucha en http://localhost:8001
    PUERTO=8001 python3 servidor.py

Estado actual: funcionan GET /libros y GET /libros/<id>. El resto está sin
implementar (TODO).
"""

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


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "ApiLibros/0.1"

    def responder(self, codigo, cuerpo=None, cabeceras=None):
        datos = b"" if cuerpo is None else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        if datos:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        for nombre, valor in (cabeceras or {}).items():
            self.send_header(nombre, valor)
        self.end_headers()
        if datos and self.command != "HEAD":
            self.wfile.write(datos)

    def do_GET(self):
        ruta = self.path.split("?", 1)[0]
        if ruta == "/libros":
            return self.responder(200, LIBROS)
        if ruta.startswith("/libros/"):
            try:
                id_libro = int(ruta.rsplit("/", 1)[-1])
            except ValueError:
                return self.responder(404, {"error": "No encontrado"})
            libro = next((libro for libro in LIBROS if libro["id"] == id_libro), None)
            if libro is not None:
                return self.responder(200, libro)
        # TODO: cabeceras de caché (ETag y Cache-Control) y respuesta 304
        return self.responder(404, {"error": "No encontrado"})

    # TODO: do_POST   → POST /libros: 201 con Location, 400 si faltan datos
    # TODO: do_DELETE → DELETE /libros/<id>: 204 si se borra, 404 si no existe
    # TODO: do_HEAD   → como GET pero sin cuerpo
    # TODO: do_OPTIONS→ CORS: responder al preflight y permitir el origen
    # TODO: do_PUT    → 405 Method Not Allowed con la cabecera Allow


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
