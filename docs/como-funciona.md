# 🛠️ Cómo funciona

El visor tiene dos partes que corren en tu compu:

1. **`visor.py`**: un servidor pequeño en `127.0.0.1:8360`. Guarda tu token, le pregunta a Life360 y
   le pasa a la página solo lo que hace falta.
2. **La página** (`visor_life360/web/`): el mapa, la lista y el chat. Habla solo con el servidor local.

```mermaid
sequenceDiagram
    participant P as Página (navegador)
    participant V as visor.py (127.0.0.1)
    participant L as Life360
    loop cada 30 s, mientras miras el mapa
        V->>L: GET /v3/circles/{id}/members
        L-->>V: ubicaciones, batería, avisos
    end
    loop cada 5 s
        P->>V: GET /api/estado
        V-->>P: datos resumidos (sin el token)
    end
    P->>V: POST /api/mensaje
    V->>L: POST /v3/circles/{id}/messages
```

