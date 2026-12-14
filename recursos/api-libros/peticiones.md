# Peticiones de comprobación

Arranca el servidor con `python3 servidor.py` y, en otra terminal:

```bash
# Ejercicio 2. Un recurso concreto
curl -i localhost:8000/libros
curl -i localhost:8000/libros/1
curl -i localhost:8000/libros/99

# Ejercicio 3. Crear recursos (201, 400) y método no permitido (405)
curl -i -X POST localhost:8000/libros \
     -H 'Content-Type: application/json' \
     -d '{"titulo":"Niebla","autor":"Unamuno","anio":1914}'
curl -i -X POST localhost:8000/libros -H 'Content-Type: application/json' -d '{"titulo":"X"}'
curl -i -X PUT localhost:8000/libros/1

# Ejercicio 4. Caché: ETag, 304 y HEAD (las mismas cabeceras que GET, sin cuerpo)
curl -I localhost:8000/libros
ETAG=$(curl -s -D - -o /dev/null localhost:8000/libros \
         | grep -i etag | tr -d '\r' | cut -d' ' -f2)
curl -i -H "If-None-Match: $ETAG" localhost:8000/libros

# Ejercicio 5. CORS: origen permitido y origen no permitido
curl -i -X OPTIONS localhost:8000/libros -H 'Origin: http://localhost:5500'
curl -i localhost:8000/libros/1 -H 'Origin: http://otro-origen.example'

# Ampliación (no puntúa): DELETE, 204 la primera vez y 404 la segunda
curl -i -X DELETE localhost:8000/libros/4
curl -i -X DELETE localhost:8000/libros/4
```
