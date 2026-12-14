## Línea de estado

| Parte | Valor | Significado | Implicación para caché |
|---|---|---|---|
| Versión | `HTTP/1.1` | Versión del protocolo HTTP usada en la respuesta. | No define por sí sola la política de caché, pero marca el contexto semántico (en HTTP/1.1 la caché se rige por cabeceras como `Cache-Control`, `Expires`, validadores, etc.). |
| Código | `200` | Éxito: la solicitud se procesó correctamente y se devuelve el recurso/respuesta solicitada. | Una respuesta `200` **puede ser almacenable** por cachés (según RFC 9111), salvo que otras cabeceras lo prohíban. Sin embargo, aquí no hay información explícita de frescura, por lo que la cacheabilidad real queda ambigua. |
| Frase de razón | `OK` | Texto descriptivo estándar asociado al código 200. | Sin efecto sobre la caché. |

## Cabeceras (línea a línea)

| Línea | Qué significa | Implicación para caché |
|---|---|---|
| `Date: Thu, 10 Dec 2026 12:49:41 GMT` | Fecha y hora (en GMT) en que el servidor originó la respuesta. | **Clave para la caché.** Las cachés la usan para calcular la edad de la respuesta (`age`) y, si no hay expiración explícita, para decidir si pueden aplicar una frescura heurística. Es una cabecera que debe conservarse. |
| `Content-Type: application/json; charset=utf-8` | El cuerpo es JSON codificado en UTF-8. | No es una directiva de caché. La caché debe almacenar esta metadata junto con la representación para servirla correctamente; no afecta si se puede cachear ni por cuánto tiempo. |
| `Transfer-Encoding: chunked` | El cuerpo se transmite en fragmentos ("chunks"); es un detalle de la transferencia HTTP/1.1. | **Sin efecto en la política de caché.** Es una cabecera *hop-by-hop* (de conexión): una caché/proxy no la reenvía tal cual ni la usa para decidir almacenamiento; almacena el cuerpo ya reconstruido. |
| `Connection: keep-alive` | Solicita mantener abierta la conexión TCP para reutilizarla en más peticiones. | **Sin efecto en la caché.** También es *hop-by-hop*: controla la conexión actual, no se almacena ni define cacheabilidad. |
| `X-RateLimit-Cost: 1.0` | Cabecera no estándar: "coste" de esta petición en el sistema de limitación de tasa. | No es una directiva de caché estándar. Si una caché almacena la respuesta, podría guardar y reutilizar este valor; para una API, eso puede exponer información contextual/obsoleta a otros clientes. |
| `X-RateLimit-Limit: 600.0` | Cabecera no estándar: máximo de unidades permitidas en la ventana. | Igual que la anterior: sin significado para la caché HTTP, pero si se cachea la respuesta se reutilizaría este dato potencialmente específico del cliente/plan. |
| `X-RateLimit-Remaining: 598.0` | Cabecera no estándar: unidades restantes en la ventana actual. | **Riesgo si se cachea.** Es un valor muy volátil y normalmente por usuario/clave. Servirlo desde caché daría información de cuota obsoleta o ajena. |
| `X-RateLimit-Reset: 1796906996` | Cabecera no estándar: momento de reinicio de la ventana (timestamp Unix en segundos). | Sin efecto en caché HTTP, pero también es dato temporal/contextual; cachearlo puede inducir a error. |
| `X-RateLimit-Window: 60` | Cabecera no estándar: tamaño de la ventana de rate limit (en segundos). | Sin efecto en caché HTTP; es metadata de la política de limitación, no de la política de almacenamiento. |
| *(línea en blanco final)* | Marca el fin de las cabeceras (y el inicio del cuerpo, que aquí no se muestra). | Sin efecto en caché. |

## Implicación global para la caché

- **No hay directivas explícitas de caché**: faltan `Cache-Control`, `Expires`, `ETag`, `Last-Modified`, `Vary` y `Age`.
- Por ello, una caché **no tiene instrucciones claras**:
  - No se indica `no-store`/`no-cache`/`private`, así que no se prohíbe explícitamente el almacenamiento.
  - No se indica `max-age` ni `Expires`, así que no hay frescura explícita; una caché podría aplicar **caché heurística** (permitida en ciertos casos para respuestas como `200`), lo cual suele ser indeseable para respuestas JSON dinámicas de API.
  - No hay validadores (`ETag`/`Last-Modified`), así que el cliente/caché no puede revalidar eficientemente con `If-None-Match`/`If-Modified-Since` para obtener un `304 Not Modified`.
- La presencia de cabeceras `X-RateLimit-*` (especialmente `Remaining` y `Reset`) sugiere una respuesta **dinámica y posiblemente específica por consumidor**, por lo que lo habitual sería evitar su reutilización compartida con algo como `Cache-Control: no-store` o `Cache-Control: private, no-cache`. Tal como está, la respuesta es **ambigua desde el punto de vista de caché** y dependiente del comportamiento heurístico de intermediarios.
