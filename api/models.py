"""
Modelos Pydantic para el API del cotizador.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class CotizacionEntrada(BaseModel):
    edad: int = Field(..., description="Edad del solicitante")
    sexo: str = Field(..., description="Hombre o Mujer")
    fumador: str = Field(..., description="Si o No")
    plazo: int = Field(..., description="Plazo en años")
    suma_asegurada: float = Field(..., alias="sumaAsegurada", description="Suma asegurada en MXN")

    model_config = {
        "populate_by_name": True,
    }

    @field_validator("sexo")
    @classmethod
    def validar_sexo(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("El sexo debe ser 'Hombre' o 'Mujer'")
        s = v.strip().lower()
        if s in ("hombre", "m"):
            return "Hombre"
        if s in ("mujer", "f"):
            return "Mujer"
        raise ValueError("El sexo debe ser 'Hombre' o 'Mujer'")

    @field_validator("fumador")
    @classmethod
    def validar_fumador(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("El fumador debe ser 'Si' o 'No'")
        s = v.strip().lower()
        if s in ("si", "sí", "s", "true", "1"):
            return "Si"
        if s in ("no", "n", "false", "0"):
            return "No"
        raise ValueError("El fumador debe ser 'Si' o 'No'")


class CotizacionResultado(BaseModel):
    edad_ajustada: int
    prima_neta: float
    prima_muerte_accidental: float
    prima_invalidez: float
    prima_riesgo: float
    prima_tarifa_anual: float
    prima_mensual: float


class CotizacionRespuesta(BaseModel):
    entrada: CotizacionEntrada
    resultado: CotizacionResultado


class CotizacionGuardada(BaseModel):
    id: int
    fecha: str
    edad: int
    sexo: str
    fumador: str
    plazo: int
    suma_asegurada: float = Field(..., alias="sumaAsegurada")
    edad_ajustada: int
    prima_neta: float
    prima_muerte_accidental: float
    prima_invalidez: float
    prima_riesgo: float
    prima_tarifa_anual: float
    prima_mensual: float

    model_config = {
        "populate_by_name": True,
    }