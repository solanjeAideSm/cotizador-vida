"""
Pruebas del motor actuarial (api.calculo) según AGENTS.md (versión vigente).
"""

import os
import sys

import pytest

# Permitir importar desde la carpeta api cuando se ejecuta pytest desde la raíz
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from api.calculo import calcular_prima


def test_caso_1():
    # Caso 1: 21, Hombre, No, 10, 1_200_000 -> prima tarifa anual ~4206.870523
    r = calcular_prima(21, "Hombre", "No", 10, 1_200_000)
    assert abs(r.prima_tarifa_anual - 4206.870523) < 0.01
    assert abs(r.prima_neta - 1263.13) < 0.01
    assert abs(r.prima_muerte_accidental - 659.25) < 0.01
    assert abs(r.prima_invalidez - 1148.63) < 0.01
    assert abs(r.prima_riesgo - 3071.02) < 0.01


def test_caso_2():
    # Caso 2: 35, Mujer, No, 20, 1_000_000 -> 7832.581287
    r = calcular_prima(35, "Mujer", "No", 20, 1_000_000)
    assert abs(r.prima_tarifa_anual - 7832.581287) < 0.01
    assert abs(r.prima_neta - 3466.84) < 0.01
    assert abs(r.prima_muerte_accidental - 417.59) < 0.01
    assert abs(r.prima_invalidez - 1833.35) < 0.01
    assert abs(r.prima_riesgo - 5717.78) < 0.01


def test_caso_3():
    # Caso 3: 40, Hombre, Si, 15, 2_000_000 -> 26951.023011
    r = calcular_prima(40, "Hombre", "Si", 15, 2_000_000)
    assert abs(r.prima_tarifa_anual - 26951.023011) < 0.01
    assert abs(r.prima_neta - 11985.57) < 0.01
    assert abs(r.prima_muerte_accidental - 717.12) < 0.01
    assert abs(r.prima_invalidez - 6971.56) < 0.01
    assert abs(r.prima_riesgo - 19674.25) < 0.01


def test_caso_4():
    # Caso 4: 28, Mujer, Si, 25, 500_000 -> 3406.133971
    r = calcular_prima(28, "Mujer", "Si", 25, 500_000)
    assert abs(r.prima_tarifa_anual - 3406.133971) < 0.01
    assert abs(r.prima_neta - 1450.60) < 0.01
    assert abs(r.prima_muerte_accidental - 221.54) < 0.01
    assert abs(r.prima_invalidez - 814.34) < 0.01
    assert abs(r.prima_riesgo - 2486.48) < 0.01


def test_error_edad_17():
    with pytest.raises(ValueError) as e:
        calcular_prima(17, "Hombre", "No", 10, 1_000_000)
    assert "edad" in str(e.value).lower()


def test_error_plazo_0():
    with pytest.raises(ValueError) as e:
        calcular_prima(30, "Hombre", "No", 0, 1_000_000)
    assert "plazo" in str(e.value).lower()


def test_error_plazo_excede_tabla():
    # edad 70, hombre, fumador -> edad ajustada 72, plazo 30 => 102 > 100
    with pytest.raises(ValueError) as e:
        calcular_prima(70, "Hombre", "Si", 30, 1_000_000)
    assert "plazo" in str(e.value).lower() or "tabla" in str(e.value).lower()


def test_error_suma_asegurada_baja():
    with pytest.raises(ValueError) as e:
        calcular_prima(30, "Hombre", "No", 10, 50_000)
    assert "suma" in str(e.value).lower() or "asegurada" in str(e.value).lower()
