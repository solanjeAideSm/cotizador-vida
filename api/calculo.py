"""
Motor actuarial para el cotizador de seguro de vida temporal.
Replica exactamente las reglas descritas en AGENTS.md (fuente: Excel_oficial_cotizador.xlsx).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple


# Parámetros fijos (según AGENTS.md)
TASA_TECNICA = 0.03
V = 1.0 / (1.0 + TASA_TECNICA)
GASTO_ADQUISICION = 0.10
GASTO_ADMIN = 0.07
UTILIDAD = 0.10
FACTOR_PRIMA_TARIFA = 1.0 - (GASTO_ADQUISICION + GASTO_ADMIN + UTILIDAD)  # 0.73


@dataclass
class TablaConmutados:
    """
    Tabla de conmutados por edad.
    Guarda dicts para acceso por edad (x).
    """
    edades: List[int]
    l: Dict[int, float]
    d: Dict[int, float]
    D: Dict[int, float]
    C: Dict[int, float]
    N: Dict[int, float]
    M: Dict[int, float]


def _ruta_data() -> Path:
    # api/calculo.py -> api/ -> raiz del proyecto
    base = Path(__file__).resolve().parent.parent
    return base / "data"


def _leer_csv_qx(nombre_archivo: str) -> List[Tuple[int, float]]:
    """
    Lee un CSV con columnas edad,qx.
    Devuelve lista de tuplas (edad, qx) en orden del archivo.
    Lanza ValueError si el archivo no existe o está mal formado.
    """
    ruta = _ruta_data() / nombre_archivo
    if not ruta.exists():
        raise ValueError(f"No se encontró el archivo de tablas: {ruta}")
    filas: List[Tuple[int, float]] = []
    try:
        with ruta.open("r", encoding="utf-8", newline="") as f:
            lector = csv.DictReader(f)
            if lector.fieldnames is None:
                raise ValueError(f"El archivo {nombre_archivo} no tiene encabezados.")
            # Normalizar nombres de columnas
            campos = {c.strip().lower(): c for c in lector.fieldnames}
            if "edad" not in campos or "qx" not in campos:
                raise ValueError(f"El archivo {nombre_archivo} debe tener columnas 'edad' y 'qx'.")
            col_edad = campos["edad"]
            col_qx = campos["qx"]
            for i, row in enumerate(lector, start=2):
                try:
                    edad = int(float(str(row[col_edad]).strip()))
                    qx = float(str(row[col_qx]).strip())
                except Exception as e:
                    raise ValueError(f"Error en {nombre_archivo} línea {i}: formato inválido ({e})")
                filas.append((edad, qx))
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"No se pudo leer {nombre_archivo}: {e}")
    if len(filas) == 0:
        raise ValueError(f"El archivo {nombre_archivo} está vacío.")
    return filas


def _construir_tabla_conmutados(filas: List[Tuple[int, float]], usar_t_edad_menos_12: bool = False) -> TablaConmutados:
    """
    Construye l, d, D, C, N, M desde (edad, qx).
    - l en primera edad = 1,000,000
    - l(x+1)=l(x)*(1-qx), d(x)=l(x)*qx
    - t = edad si usar_t_edad_menos_12 False; t = edad-12 si True (solo para 2000-I según nota),
      pero el AGENTS dice: "t = edad (en la 2000-I el Excel usa t = edad − 12, lo que no altera los cocientes)".
      Para replicar exactamente los cocientes A1 y ax:n del Excel, usamos t = edad en todos los casos
      (porque los cocientes quedan iguales). Implementamos igual que el texto: t = edad.
    - D(x)=v^t*l(x); C(x)=v^(t+1)*d(x)
    - N(x)=sum D desde x hasta el final; M(x)=sum C desde x hasta el final
    - En la última edad, C se toma como 0 en el contexto del Excel (aquí calculamos d y C normalmente,
      pero en formulas de invalidez/muerte accidental del Excel se usa el patrón indicado; para las tablas
      generales, C de la última fila se calcula normal; el detalle del "C vacío" se maneja en la lógica
      específica si aplica).
    """
    # Ordenar por edad por seguridad
    filas_orden = sorted(filas, key=lambda x: x[0])
    edades = [e for e, _ in filas_orden]
    qmap = {e: q for e, q in filas_orden}

    l_map: Dict[int, float] = {}
    d_map: Dict[int, float] = {}

    # l primera edad = 1,000,000
    l_actual = 1_000_000.0
    for i, edad in enumerate(edades):
        qx = qmap[edad]
        l_map[edad] = l_actual
        d_map[edad] = l_actual * qx
        # calcular l de la siguiente edad
        if i < len(edades) - 1:
            l_actual = l_actual * (1.0 - qx)
        else:
            # última edad
            l_actual = l_actual * (1.0 - qx)

    D_map: Dict[int, float] = {}
    C_map: Dict[int, float] = {}
    for edad in edades:
        t = float(edad)  # t = edad (nota: Excel 2000-I usa t=edad-12 pero no altera cocientes)
        if usar_t_edad_menos_12:
            t = float(edad - 12)
        D_map[edad] = (V ** t) * l_map[edad]
        C_map[edad] = (V ** (t + 1.0)) * d_map[edad]

    # N(x)=sum D desde x hasta final
    N_map: Dict[int, float] = {}
    M_map: Dict[int, float] = {}
    # calcular de abajo hacia arriba
    sumaN = 0.0
    sumaM = 0.0
    for edad in reversed(edades):
        sumaN += D_map[edad]
        sumaM += C_map[edad]
        N_map[edad] = sumaN
        M_map[edad] = sumaM

    return TablaConmutados(edades=edades, l=l_map, d=d_map, D=D_map, C=C_map, N=N_map, M=M_map)


@lru_cache(maxsize=1)
def tabla_2000i() -> TablaConmutados:
    filas = _leer_csv_qx("tabla_2000I.csv")
    # Según AGENTS: "t = edad (en la 2000-I el Excel usa t = edad − 12, lo que no altera los cocientes)"
    return _construir_tabla_conmutados(filas, usar_t_edad_menos_12=False)


@lru_cache(maxsize=1)
def tabla_macc2013() -> TablaConmutados:
    filas = _leer_csv_qx("tabla_MACC2013.csv")
    return _construir_tabla_conmutados(filas, usar_t_edad_menos_12=False)


@lru_cache(maxsize=1)
def tabla_cueto() -> TablaConmutados:
    filas = _leer_csv_qx("tabla_Cueto_invalidez.csv")
    return _construir_tabla_conmutados(filas, usar_t_edad_menos_12=False)


def calcular_edad_ajustada(edad: int, sexo: str, fumador: str) -> int:
    """
    Edad ajustada:
    - mujer: edad - 3; hombre: edad
    - fumador: +2
    """
    sexo_norm = sexo.strip().lower()
    fum_norm = fumador.strip().lower()
    if sexo_norm in ("mujer", "femenino", "f"):
        edad_base = edad - 3
    else:
        # Hombre por defecto si ya validamos antes
        edad_base = edad
    if fum_norm in ("si", "sí", "s", "true", "1"):
        edad_base += 2
    return int(edad_base)


def _buscar_y(tabla: TablaConmutados, x: int) -> int:
    """
    y = mayor edad de la tabla que sea <= x (BUSCARV aproximado).
    """
    edades = tabla.edades
    # buscar el mayor <= x
    y = edades[0]
    for e in edades:
        if e <= x:
            y = e
        else:
            break
    return y


def _buscar_z(tabla: TablaConmutados, y_mas_n: float) -> int:
    """
    z = mayor edad de la tabla que sea <= y+n (BUSCARV aproximado).
    """
    edades = tabla.edades
    z = edades[0]
    for e in edades:
        if e <= y_mas_n:
            z = e
        else:
            break
    return z


@dataclass
class ResultadoCalculo:
    edad_ajustada: int
    prima_neta: float
    prima_muerte_accidental: float
    prima_invalidez: float
    prima_riesgo: float
    prima_tarifa_anual: float
    prima_mensual: float


def validar_entradas(edad: int, sexo: str, fumador: str, plazo: int, suma_asegurada: float) -> None:
    """
    Valida entradas según AGENTS.md. Lanza ValueError con mensaje en español.
    """
    # edad
    if not isinstance(edad, int) or isinstance(edad, bool):
        raise ValueError("La edad debe estar entre 18 y 70 años")
    if edad < 18 or edad > 70:
        raise ValueError("La edad debe estar entre 18 y 70 años")

    # sexo
    sexo_norm = sexo.strip().capitalize() if isinstance(sexo, str) else ""
    if sexo_norm not in ("Hombre", "Mujer"):
        # aceptar también minúsculas comunes
        if str(sexo).strip().lower() in ("hombre", "m"):
            pass
        elif str(sexo).strip().lower() in ("mujer", "f"):
            pass
        else:
            raise ValueError("El sexo debe ser 'Hombre' o 'Mujer'")

    # fumador
    fum_norm = str(fumador).strip().lower()
    if fum_norm not in ("si", "sí", "no", "s", "n", "true", "false", "1", "0"):
        raise ValueError("El fumador debe ser 'Si' o 'No'")
    # normalizar a Si/No
    if fum_norm not in ("si", "sí", "s", "true", "1"):
        if fum_norm not in ("no", "n", "false", "0"):
            raise ValueError("El fumador debe ser 'Si' o 'No'")

    # plazo
    if not isinstance(plazo, int) or isinstance(plazo, bool):
        raise ValueError("El plazo debe estar entre 1 y 30 años")
    if plazo < 1 or plazo > 30:
        raise ValueError("El plazo debe estar entre 1 y 30 años")

    # suma asegurada
    try:
        sa = float(suma_asegurada)
    except Exception:
        raise ValueError("La suma asegurada debe estar entre 100000 y 10000000 MXN")
    if sa < 100_000 or sa > 10_000_000:
        raise ValueError("La suma asegurada debe estar entre 100000 y 10000000 MXN")

    # plazo + edad ajustada <= 100
    edad_aj = calcular_edad_ajustada(edad, sexo, fumador)
    if (edad_aj + plazo) > 100:
        raise ValueError("El plazo excede la edad máxima de la tabla")


def calcular_prima(edad: int, sexo: str, fumador: str, plazo: int, suma_asegurada: float) -> ResultadoCalculo:
    """
    Calcula prima según reglas de AGENTS.md.
    """
    # Validar
    validar_entradas(edad, sexo, fumador, plazo, suma_asegurada)

    sa = float(suma_asegurada)
    edad_aj = calcular_edad_ajustada(edad, sexo, fumador)

    # Tablas
    t2000 = tabla_2000i()
    tmacc = tabla_macc2013()
    tcueto = tabla_cueto()

    # --- Prima neta nivelada (2000-I) ---
    x = edad_aj
    n = plazo
    # Verificar que x+n no exceda el máximo de la tabla (ya validado, pero por seguridad)
    if x not in t2000.D or (x + n) > max(t2000.edades):
        raise ValueError("El plazo excede la edad máxima de la tabla")
    # M(x+n): si x+n está en tabla usarlo, si no, usar el máximo <= x+n (pero ya validamos <=100)
    x_n = x + n
    if x_n not in t2000.M:
        # buscar el mayor <= x_n
        x_n_bus = _buscar_z(t2000, x_n)
    else:
        x_n_bus = x_n

    Dx = t2000.D[x]
    Mx = t2000.M[x]
    Mx_n = t2000.M[x_n_bus]
    Nx = t2000.N[x]
    Nx_n = t2000.N[x_n_bus]

    A1_xn = (Mx - Mx_n) / Dx
    ax_n = (Nx - Nx_n) / Dx
    if ax_n == 0:
        raise ValueError("No se puede calcular la prima (anualidad cero).")
    prima_neta = (A1_xn / ax_n) * sa

    # --- Muerte accidental (MACC2013) ---
    y_m = _buscar_y(tmacc, x)
    z_m = _buscar_z(tmacc, y_m + n)
    Dy_m = tmacc.D.get(y_m)
    if Dy_m is None or Dy_m == 0:
        prima_macc = 0.0
    else:
        My = tmacc.M[y_m]
        Mz = tmacc.M.get(z_m, 0.0)
        Ny = tmacc.N[y_m]
        # Anualidad temporal anticipada según la regla 4 vigente de AGENTS.md:
        # se resta N(z), no C(z); en el Excel el BUSCARV toma la columna 8 (N).
        Nz = tmacc.N.get(z_m, 0.0)
        temporal_m = (My - Mz) / Dy_m
        anualidad_m = (Ny - Nz) / Dy_m
        if anualidad_m == 0:
            prima_macc = 0.0
        else:
            prima_macc = (temporal_m / anualidad_m) * sa

    # --- Invalidez (Cueto) ---
    if x > 60:
        prima_invalidez = 0.0
    else:
        y_i = _buscar_y(tcueto, x)
        # En Cueto, si x > 60 usar 60 (ya cubierto)
        z_i = _buscar_z(tcueto, y_i + n)
        Dy_i = tcueto.D.get(y_i)
        if Dy_i is None or Dy_i == 0:
            prima_invalidez = 0.0
        else:
            Myi = tcueto.M[y_i]
            Mzi = tcueto.M.get(z_i, 0.0)
            Nyi = tcueto.N[y_i]
            # Igual que en muerte accidental: anualidad temporal anticipada
            # (N(y) - N(z)) / D(y), con N de la columna 8 del Excel.
            Nzi = tcueto.N.get(z_i, 0.0)
            temporal_i = (Myi - Mzi) / Dy_i
            anualidad_i = (Nyi - Nzi) / Dy_i
            if anualidad_i == 0:
                prima_invalidez = 0.0
            else:
                prima_invalidez = (temporal_i / anualidad_i) * sa

    # Totales
    prima_riesgo = prima_neta + prima_macc + prima_invalidez
    prima_tarifa_anual = prima_riesgo / FACTOR_PRIMA_TARIFA
    prima_mensual = prima_tarifa_anual / 12.0

    return ResultadoCalculo(
        edad_ajustada=edad_aj,
        prima_neta=prima_neta,
        prima_muerte_accidental=prima_macc,
        prima_invalidez=prima_invalidez,
        prima_riesgo=prima_riesgo,
        prima_tarifa_anual=prima_tarifa_anual,
        prima_mensual=prima_mensual,
    )