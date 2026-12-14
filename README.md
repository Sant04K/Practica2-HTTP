# Practica2-HTTP

Práctica de HTTP en Python con la biblioteca estándar. El proyecto incluye una pequeña API REST de libros y un script que consulta la temperatura actual en Open-Meteo.

## Contenido

- API de libros implementada con `http.server`, sin dependencias externas.
- Lectura de colección y de recursos individuales.
- Creación de libros con `POST`.
- Caché con `ETag`, `Cache-Control` y respuestas `304 Not Modified`.
- Soporte de `HEAD` y preflight CORS con `OPTIONS`.
- Script `consulta_tiempo.py` para consultar el tiempo con `urllib`.

## Requisitos

- Python 3.8 o superior.
- Conexión a internet para ejecutar `consulta_tiempo.py`.

No hay que instalar paquetes: todo usa la biblioteca estándar de Python.

## API de libros

Arranca el servidor desde la carpeta del proyecto:

```bash
cd recursos/api-libros
python3 servidor.py
```

Escucha por defecto en:

```text
http://localhost:8000
```

También se puede elegir otro puerto:

```bash
python3 servidor.py 8001
```

o mediante la variable de entorno `PUERTO`:

```bash
PUERTO=8001 python3 servidor.py
```

### Endpoints

| Método | Ruta | Descripción | Respuesta correcta | Errores |
|---|---|---|---|---|
| `GET` | `/libros` | Devuelve todos los libros | `200` + JSON | — |
| `GET` | `/libros/<id>` | Devuelve un libro concreto | `200` + JSON | `404` si no existe |
| `HEAD` | `/libros` y `/libros/<id>` | Igual que `GET`, pero sin cuerpo | `200` con las mismas cabeceras | `404` si no existe |
| `POST` | `/libros` | Crea un libro | `201` + `Location` + JSON | `400` si faltan `titulo` o `autor`, o si el JSON es inválido |
| `PUT` | `/libros/<id>` | Método no permitido | — | `405` + `Allow: GET` |
| `OPTIONS` | `/libros` y `/libros/<id>` | Respuesta al preflight CORS | `204` | `404` si la ruta no es válida |

`DELETE` todavía no está implementado.

### Crear un libro

El cuerpo debe ser un objeto JSON con `titulo` y `autor`. El campo `anio` es opcional.

```bash
curl -i -X POST http://localhost:8000/libros \
  -H 'Content-Type: application/json' \
  -d '{"titulo":"Niebla","autor":"Unamuno","anio":1914}'
```

Respuesta esperada:

```http
HTTP/1.1 201 Created
Location: /libros/4
Content-Type: application/json; charset=utf-8

{"id": 4, "titulo": "Niebla", "autor": "Unamuno", "anio": 1914}
```

Si falta `titulo` o `autor`:

```json
{"error": "Faltan datos: autor"}
```

### Caché y ETag

Las respuestas de lectura incluyen:

```http
ETag: "..."
Cache-Control: max-age=60
```

Si el cliente envía el mismo ETag en `If-None-Match`, el servidor responde `304 Not Modified` sin cuerpo:

```bash
ETAG=$(curl -s -D - -o /dev/null http://localhost:8000/libros \
       | grep -i etag | tr -d '\r' | cut -d' ' -f2)

curl -i -H "If-None-Match: $ETAG" http://localhost:8000/libros
```

### CORS

El único origen permitido es:

```text
http://localhost:5500
```

Ejemplo de preflight:

```bash
curl -i -X OPTIONS http://localhost:8000/libros \
  -H 'Origin: http://localhost:5500' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: content-type'
```

Cabeceras devueltas para el origen permitido:

```http
Access-Control-Allow-Origin: http://localhost:5500
Access-Control-Allow-Methods: GET, HEAD, POST, OPTIONS
Access-Control-Allow-Headers: Content-Type, If-None-Match
Access-Control-Max-Age: 600
Vary: Origin
```

Con un origen distinto no se envía `Access-Control-Allow-Origin`.

### Más pruebas

En `recursos/api-libros/peticiones.md` hay una colección de peticiones `curl` para comprobar lecturas, creación, errores, caché, CORS y `PUT`.

## Consulta del tiempo

El script `consulta_tiempo.py` consulta la temperatura actual en Open-Meteo para Madrid, usando las coordenadas configuradas en el propio archivo.

```bash
python3 consulta_tiempo.py
```

Salida de ejemplo:

```text
Temperatura actual en Madrid: 0.1 °C
```

### Códigos de salida

| Código | Significado |
|---|---|
| `0` | Consulta correcta |
| `1` | Error de red o tiempo de espera agotado |
| `2` | La API respondió con un código distinto de 200 |
| `3` | JSON inválido o respuesta sin una temperatura válida |

Para cambiar de localidad, edita `LOCALIDAD`, `LATITUD` y `LONGITUD` al principio de `consulta_tiempo.py`. Las coordenadas son las que se envían a la API; `LOCALIDAD` solo se usa como etiqueta en la salida.

## Estructura del proyecto

```text
.
├── README.md
├── consulta_tiempo.py
├── promts.md
├── cabeceras.txt
├── cuerpo.json
├── explicacion.md
└── recursos
    └── api-libros
        ├── peticiones.md
        └── servidor.py
```

- `consulta_tiempo.py`: cliente de Open-Meteo.
- `promts.md`: registro de las peticiones que modificaron el proyecto.
- `cabeceras.txt`, `cuerpo.json` y `explicacion.md`: material de análisis HTTP.
- `recursos/api-libros/servidor.py`: servidor de la API.
- `recursos/api-libros/peticiones.md`: peticiones de comprobación.

## Notas

- Los libros se guardan en memoria: al reiniciar el servidor se pierden los cambios.
- `PUT` no modifica libros; responde `405 Method Not Allowed` con la cabecera `Allow`.
- Si el puerto 8000 está ocupado, arranca el servidor con otro puerto, por ejemplo `python3 servidor.py 8001`.
