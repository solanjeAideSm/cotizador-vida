"""
API FastAPI para el cotizador de seguro de vida.
Sirve también el frontend estático (carpeta web/) desde el mismo servicio.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db
from .calculo import calcular_prima
from .models import (
    CotizacionEntrada,
    CotizacionGuardada,
    CotizacionRespuesta,
    CotizacionResultado,
)

# Rutas calculadas desde la ubicación de este archivo (independientes del CWD)
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
WEB_DIR = BASE_DIR.parent / "web"
DB_PATH = BASE_DIR / "cotizador.db"  # ruta de referencia; db.py usa su propia ruta absoluta


app = FastAPI(title="Cotizador de Seguro de Vida (Académico)")

# CORS para servir web desde otro puerto (ej. 5500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    try:
        db.inicializar_db()
    except Exception as e:
        # Si falla la DB, mostrar mensaje claro
        print(f"Error al inicializar la base de datos: {e}")
        raise


@app.get("/api")
def info_api():
    """Información básica del API."""
    return {
        "mensaje": "API del Cotizador de Seguro de Vida (proyecto académico ENES UMSNH)",
        "docs": "/docs",
    }


@app.post("/cotizar", response_model=CotizacionRespuesta)
def cotizar(entrada: CotizacionEntrada):
    try:
        resultado = calcular_prima(
            edad=entrada.edad,
            sexo=entrada.sexo,
            fumador=entrada.fumador,
            plazo=entrada.plazo,
            suma_asegurada=entrada.suma_asegurada,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return CotizacionRespuesta(
        entrada=entrada,
        resultado=CotizacionResultado(
            edad_ajustada=resultado.edad_ajustada,
            prima_neta=resultado.prima_neta,
            prima_muerte_accidental=resultado.prima_muerte_accidental,
            prima_invalidez=resultado.prima_invalidez,
            prima_riesgo=resultado.prima_riesgo,
            prima_tarifa_anual=resultado.prima_tarifa_anual,
            prima_mensual=resultado.prima_mensual,
        ),
    )


@app.post("/cotizaciones", response_model=CotizacionGuardada, status_code=201)
def crear_cotizacion(entrada: CotizacionEntrada):
    try:
        resultado = calcular_prima(
            edad=entrada.edad,
            sexo=entrada.sexo,
            fumador=entrada.fumador,
            plazo=entrada.plazo,
            suma_asegurada=entrada.suma_asegurada,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    datos_entrada = {
        "edad": entrada.edad,
        "sexo": entrada.sexo,
        "fumador": entrada.fumador,
        "plazo": entrada.plazo,
        "suma_asegurada": entrada.suma_asegurada,
    }
    resultado_dict = {
        "edad_ajustada": resultado.edad_ajustada,
        "prima_neta": resultado.prima_neta,
        "prima_muerte_accidental": resultado.prima_muerte_accidental,
        "prima_invalidez": resultado.prima_invalidez,
        "prima_riesgo": resultado.prima_riesgo,
        "prima_tarifa_anual": resultado.prima_tarifa_anual,
        "prima_mensual": resultado.prima_mensual,
    }
    nuevo_id = db.guardar_cotizacion(datos_entrada, resultado_dict)
    guardada = db.obtener_cotizacion(nuevo_id)
    if guardada is None:
        raise HTTPException(status_code=500, detail="No se pudo recuperar la cotización guardada.")
    # Mapear suma_asegurada -> sumaAsegurada en respuesta (alias)
    return CotizacionGuardada(
        id=guardada["id"],
        fecha=guardada["fecha"],
        edad=guardada["edad"],
        sexo=guardada["sexo"],
        fumador=guardada["fumador"],
        plazo=guardada["plazo"],
        sumaAsegurada=guardada["suma_asegurada"],
        edad_ajustada=guardada["edad_ajustada"],
        prima_neta=guardada["prima_neta"],
        prima_muerte_accidental=guardada["prima_muerte_accidental"],
        prima_invalidez=guardada["prima_invalidez"],
        prima_riesgo=guardada["prima_riesgo"],
        prima_tarifa_anual=guardada["prima_tarifa_anual"],
        prima_mensual=guardada["prima_mensual"],
    )


@app.get("/cotizaciones")
def listar():
    filas = db.listar_cotizaciones(limite=50)
    # Adaptar claves para alias
    resultado = []
    for f in filas:
        resultado.append(
            {
                "id": f["id"],
                "fecha": f["fecha"],
                "edad": f["edad"],
                "sexo": f["sexo"],
                "fumador": f["fumador"],
                "plazo": f["plazo"],
                "sumaAsegurada": f["suma_asegurada"],
                "edad_ajustada": f["edad_ajustada"],
                "prima_neta": f["prima_neta"],
                "prima_muerte_accidental": f["prima_muerte_accidental"],
                "prima_invalidez": f["prima_invalidez"],
                "prima_riesgo": f["prima_riesgo"],
                "prima_tarifa_anual": f["prima_tarifa_anual"],
                "prima_mensual": f["prima_mensual"],
            }
        )
    return resultado


@app.get("/cotizaciones/{cotizacion_id}")
def obtener(cotizacion_id: int):
    f = db.obtener_cotizacion(cotizacion_id)
    if f is None:
        raise HTTPException(status_code=404, detail="Cotización no encontrada.")
    return {
        "id": f["id"],
        "fecha": f["fecha"],
        "edad": f["edad"],
        "sexo": f["sexo"],
        "fumador": f["fumador"],
        "plazo": f["plazo"],
        "sumaAsegurada": f["suma_asegurada"],
        "edad_ajustada": f["edad_ajustada"],
        "prima_neta": f["prima_neta"],
        "prima_muerte_accidental": f["prima_muerte_accidental"],
        "prima_invalidez": f["prima_invalidez"],
        "prima_riesgo": f["prima_riesgo"],
        "prima_tarifa_anual": f["prima_tarifa_anual"],
        "prima_mensual": f["prima_mensual"],
    }


@app.delete("/cotizaciones/{cotizacion_id}", status_code=204)
def eliminar(cotizacion_id: int):
    ok = db.eliminar_cotizacion(cotizacion_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Cotización no encontrada.")
    return JSONResponse(status_code=204, content=None)


# Montar archivos estáticos al final para no tapar las rutas del API.
# html=True permite servir index.html en "/" y archivos como historial.html.
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
