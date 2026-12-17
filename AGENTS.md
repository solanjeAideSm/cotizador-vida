# AGENTS.md — Cotizador de Seguro de Vida

## meta

Construir una página web que, con los datos del solicitante (edad, sexo,
tabaquismo, plazo y suma asegurada), calcule la **prima de tarifa anual**
(costo del seguro) y su equivalente mensual de un seguro de vida temporal
con coberturas de muerte accidental e invalidez, **replicando exactamente**
el archivo `Excel_oficial_cotizador.xlsx` (hoja `Tablas_Biométricas`), y
que guarde cada cotización en una base de datos SQLite.

Proyecto académico (Lic. en Actuaría y Ciencias de Datos, ENES UMSNH).
Es un caso de estudio **inspirado** en un seguro de vida de GNP; no está
afiliado a GNP Seguros, no usa su logotipo ni su marca y los resultados
no son una oferta comercial.

## objetivos (medibles)

1. El API calcula la prima neta nivelada, las primas de muerte accidental
   e invalidez, la prima de riesgo y la prima de tarifa, y coincide con el
   Excel con un error menor a **$0.01** en los 4 casos de la sección
   *verificación*.
2. `POST /cotizaciones` guarda cada cotización válida en SQLite y
   `GET /cotizaciones` la devuelve (historial).
3. Las entradas inválidas se rechazan con código **422** y un mensaje en
   español; el API nunca responde 500 por datos del usuario.
4. La página web muestra el desglose completo (edad ajustada, prima neta,
   coberturas, prima de riesgo, prima de tarifa anual y mensual) y el
   aviso académico siempre visible.
5. El frontend sigue la skill `design-taste-frontend` y funciona en
   escritorio y en celular (ancho de 375 px).
6. Existe `tests/test_calculo.py` con los 4 casos de verificación y los
   casos de error; `pytest` pasa al 100 %.

## stack

- Backend: Python 3 + **FastAPI** + Uvicorn + Pydantic.
- Base de datos: **SQLite** (módulo `sqlite3` de la biblioteca estándar).
- Frontend: **HTML + CSS + JavaScript** sin frameworks (`fetch` al API).
- Pruebas: `pytest`.
- Entorno: `mise` (como en el proyecto de la librería).

## reglas para el agente

- **Usa el MCP context7 antes de escribir código de FastAPI, Pydantic o
  SQLite** para consultar la documentación vigente (no inventes APIs).
- **Usa la skill `design-taste-frontend`** (en `.agents/skills/`) antes de
  escribir o modificar HTML/CSS/JS.
- No cambies fórmulas, tasas ni tablas: el Excel es la fuente de verdad.
  Si algo del Excel no queda claro, pregunta antes de cambiarlo.
- Escribe comentarios en español en todo el código.
- No uses logotipos, colores corporativos ni el nombre comercial de GNP
  como marca del sitio.

## estructura de carpetas

```
cotizador/
├── AGENTS.md
├── opencode.json
├── mise.toml
├── .agents/skills/design-taste-frontend/   (skill copiada)
├── data/
│   ├── tabla_2000I.csv            (edad,qx  12–100)
│   ├── tabla_MACC2013.csv         (edad,qx  0–110)
│   └── tabla_Cueto_invalidez.csv  (edad,qx  15–60)
├── api/
│   ├── main.py          (rutas FastAPI y CORS)
│   ├── calculo.py       (motor actuarial, sin dependencias web)
│   ├── models.py        (modelos Pydantic de entrada y salida)
│   ├── db.py            (conexión y esquema SQLite)
│   └── requirements.txt
├── web/
│   ├── index.html       (formulario + resultado + aviso)
│   ├── historial.html   (tabla de cotizaciones guardadas)
│   ├── app.js
│   └── estilos.css
└── tests/
    └── test_calculo.py
```

## reglas de negocio (idénticas al Excel)

Parámetros fijos: tasa técnica `i = 3 %`, `v = 1/(1+i)`; gastos de
adquisición 10 %, gastos de administración 7 %, utilidad 10 %
(total **27 %**).

1. **Edad ajustada** (celdas AV8 y AV12):
   - mujer: `edad − 3`; hombre: `edad`.
   - fumador: `+ 2` sobre la anterior.
2. **Conmutados** para cada tabla (se calculan desde los CSV de `data/`):
   - `l` de la primera edad = 1 000 000; `l(x+1) = l(x)·(1 − q(x))`;
     `d(x) = l(x)·q(x)`.
   - `D(x) = v^t·l(x)`; `C(x) = v^(t+1)·d(x)`; `N(x) = Σ D` desde x hasta
     el final; `M(x) = Σ C` desde x hasta el final (t = edad; en la 2000-I
     el Excel usa t = edad − 12, lo que no altera los cocientes).
   - En la **última edad** de cada tabla `C = 0` (el Excel multiplica por
     una celda vacía).
3. **Prima neta nivelada** (vida temporal, tabla CNSF 2000-I, celda AV16),
   con x = edad ajustada y n = plazo:
   - `A¹x:n = (M(x) − M(x+n)) / D(x)`
   - `äx:n = (N(x) − N(x+n)) / D(x)`
   - `PNN = A¹x:n / äx:n · SA`
4. **Muerte accidental** (tabla CNSF MAcc 2013, celda AV19) e
   **invalidez** (tabla Cueto, celda AV21), con la misma edad ajustada.
   Igual que el Excel (columnas Z/AA y AN/AO):
   - `y` = mayor edad de la tabla que sea ≤ x (BUSCARV aproximado). En
     Cueto, si x > 60 se usa 60.
   - `z` = mayor edad de la tabla que sea ≤ y + n.
   - `Temporal = (M(y) − M(z)) / D(y)`
   - `Anualidad = (N(y) − N(z)) / D(y)` (anualidad temporal anticipada;
     en el Excel el BUSCARV toma la columna 8, que es N).
   - `Prima cobertura = Temporal / Anualidad · SA`.
   - La tabla de Cueto termina en 60: la cobertura de invalidez se otorga
     hasta los 60 años y vale 0 si la edad ajustada es mayor que 60.
5. **Prima de riesgo** = PNN + muerte accidental + invalidez (AV23).
6. **Prima de tarifa anual** = prima de riesgo / (1 − 0.27) (AV26).
7. **Prima mensual de referencia** = prima de tarifa anual / 12 (el Excel
   no tiene recargo por pago fraccionado; mostrarla como referencia).
8. Redondear a 2 decimales **solo al mostrar**; calcular con precisión
   completa.

## validación y manejo de errores

| Campo | Regla | Error |
|---|---|---|
| edad | entero de 18 a 70 | 422 "La edad debe estar entre 18 y 70 años" |
| sexo | `Hombre` o `Mujer` | 422 |
| fumador | `Si` o `No` | 422 |
| plazo | entero de 1 a 30 años | 422 |
| plazo + edad ajustada | ≤ 100 (límite de la 2000-I) | 422 "El plazo excede la edad máxima de la tabla" |
| suma asegurada | de 100 000 a 10 000 000 MXN | 422 |

- Validar en el frontend (mensaje junto al campo) **y** en el API
  (Pydantic + validación propia en `calculo.py`).
- Si un CSV falta o está mal formado, el API no arranca y muestra un
  mensaje claro en consola.
- Si el API no responde, la página muestra "No se pudo conectar con el
  servidor" en lugar de quedarse en blanco.
- Nunca mostrar `NaN`, `Infinity` ni trazas de Python al usuario.

## base de datos

Tabla `cotizaciones` en `api/cotizador.db` (se crea al iniciar):
`id` (PK autoincremental), `fecha` (ISO 8601), `edad`, `sexo`, `fumador`,
`plazo`, `suma_asegurada`, `edad_ajustada`, `prima_neta`,
`prima_muerte_accidental`, `prima_invalidez`, `prima_riesgo`,
`prima_tarifa_anual`, `prima_mensual`.

## api

- `GET /`: información básica y enlace a `/docs`.
- `POST /cotizar`: calcula sin guardar.
- `POST /cotizaciones`: calcula y guarda (201).
- `GET /cotizaciones`: lista las últimas 50 (más reciente primero).
- `GET /cotizaciones/{id}`: una cotización (404 si no existe).
- `DELETE /cotizaciones/{id}`: borra (204).

CORS habilitado para servir `web/` desde otro puerto.

## frontend

- Formulario con los 5 datos, botón "Cotizar" y botón "Guardar
  cotización".
- Tarjeta de resultado con el desglose del punto *reglas de negocio*.
- Página de historial con la tabla de `GET /cotizaciones`.
- **Aviso visible en todas las páginas** (pie o franja superior):
  "Proyecto académico ENES UMSNH. Caso de estudio inspirado en un seguro
  de vida de GNP; no afiliado a GNP Seguros. Cifras ilustrativas, no
  constituyen una oferta."
- Formato de moneda `es-MX` (`$1,263.13`).

## ejecución

```
mise use python@3.13
mise exec -- pip install -r api/requirements.txt
mise exec -- uvicorn api.main:app --reload        # API en :8000
mise exec -- python -m http.server 5500 -d web    # web en :5500
mise exec -- pytest -q
```

## verificación

Valores obtenidos al recalcular el Excel (LibreOffice) con cada
caso. La prueba pasa si la diferencia es menor a $0.01.

| # | Edad | Sexo | Fuma | Plazo | SA | Edad aj. | Prima neta | Muerte acc. | Invalidez | Prima riesgo | **Prima tarifa anual** | Mensual |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 21 | Hombre | No | 10 | 1,200,000 | 21 | 1,263.13 | 659.25 | 1,148.63 | 3,071.02 | **4,206.87** | 350.57 |
| 2 | 35 | Mujer | No | 20 | 1,000,000 | 32 | 3,466.84 | 417.59 | 1,833.35 | 5,717.78 | **7,832.58** | 652.72 |
| 3 | 40 | Hombre | Si | 15 | 2,000,000 | 42 | 11,985.57 | 717.12 | 6,971.56 | 19,674.25 | **26,951.02** | 2,245.92 |
| 4 | 28 | Mujer | Si | 25 | 500,000 | 27 | 1,450.60 | 221.54 | 814.34 | 2,486.48 | **3,406.13** | 283.84 |

Valores con más decimales para las pruebas (prima de tarifa anual):
1 → 4206.870523, 2 → 7832.581287, 3 → 26951.023011, 4 → 3406.133971.

Casos de error que también deben probarse: edad 17 → 422; plazo 0 → 422;
edad 70, hombre, fumador, plazo 30 (72 + 30 > 100) → 422;
suma asegurada 50 000 → 422.

## casos operacionales

1. Cotizar sin guardar. 2. Cotizar y guardar. 3. Consultar historial.
4. Borrar una cotización. 5. Entrada inválida (mensaje de error).
6. API apagado (mensaje de conexión).

## publicación

- Servicio: Render (plan gratuito), tipo Web Service.
- Comando de instalación: `pip install -r api/requirements.txt`
- Comando de inicio: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- Nota: en el plan gratuito de Render, la base de datos SQLite (`api/cotizador.db`) se borra cuando el servicio se reinicia o vuelve a desplegarse, por lo que el historial en línea es temporal.
