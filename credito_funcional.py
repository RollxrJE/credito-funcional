"""
credito_funcional.py
Módulo de microcréditos refactorizado: Datos / Cálculos / Acciones.

Flujo del orquestador:  Leer estado -> Calcular decisión -> Escribir estado
"""
from __future__ import annotations

import datetime
import random
from dataclasses import dataclass, replace
from typing import Callable, Dict, List, Optional

# =============================================================================
# CAPA 1: DATOS INMUTABLES
# (frozen=True: ningún campo puede reasignarse tras crear la instancia)
# =============================================================================

@dataclass(frozen=True)
class Cliente:
    """Registro del cliente tal como vive en la 'base de datos'."""
    cedula: str
    nombre: str
    ingresos: float
    deudas: float
    es_socio_vip: bool
    ultima_evaluacion: Optional[str] = None


@dataclass(frozen=True)
class SolicitudEvaluacion:
    """Entrada COMPLETA del núcleo puro. Incluye score y fecha ya obtenidos,
    para que el cálculo no necesite consultar nada externo."""
    cedula: str
    monto_solicitado: float
    plazo_meses: int
    ingresos: float
    deudas: float
    es_socio_vip: bool
    score_buro: int
    fecha: str  # ISO 8601, p. ej. "2026-12-06"


@dataclass(frozen=True)
class DictamenCredito:
    """Resultado inmutable de la evaluación."""
    cedula: str
    aprobado: bool
    cuota_mensual: float
    tasa_aplicada: float
    fecha: str


# Constantes de negocio (datos inmutables, no variables globales mutables)
SCORE_MINIMO: int = 650
PORCENTAJE_CAPACIDAD: float = 0.40
TASA_ESTIMACION: float = 0.12   # interés plano usado para estimar la cuota
TASA_ESTANDAR: float = 0.12
TASA_VIP: float = 0.09


# =============================================================================
# CAPA 2: NÚCLEO DE CÁLCULOS PUROS
# Sin datetime, random, print, I/O ni globales mutables.
# Mismo input -> mismo output, siempre.
# =============================================================================

def calcular_capacidad_pago(ingresos: float, deudas: float) -> float:
    """40 % del ingreso libre (ingresos - deudas)."""
    return (ingresos - deudas) * PORCENTAJE_CAPACIDAD


def calcular_cuota_estimada(monto: float, plazo_meses: int) -> float:
    """Cuota con interés plano del 12 % (usada para decidir la aprobación)."""
    return (monto / plazo_meses) * (1 + TASA_ESTIMACION)


def es_aprobado(score_buro: int, cuota_estimada: float, capacidad_pago: float) -> bool:
    """Regla de aprobación: score suficiente Y cuota dentro de la capacidad."""
    return score_buro >= SCORE_MINIMO and cuota_estimada <= capacidad_pago


def asignar_tasa(aprobado: bool, es_socio_vip: bool) -> float:
    """Tasa VIP (9 %) solo si fue aprobado y es socio VIP; si no, 12 %."""
    return TASA_VIP if (aprobado and es_socio_vip) else TASA_ESTANDAR


def calcular_cuota_mensual(monto: float, plazo_meses: int, tasa: float) -> float:
    """Cuota final redondeada a 2 decimales con la tasa asignada."""
    return round((monto / plazo_meses) * (1 + tasa), 2)


def evaluar_solicitud(solicitud: SolicitudEvaluacion) -> DictamenCredito:
    """Composición de cálculos puros: SolicitudEvaluacion -> DictamenCredito."""
    if solicitud.plazo_meses <= 0:
        raise ValueError("El plazo debe ser mayor que cero")

    capacidad = calcular_capacidad_pago(solicitud.ingresos, solicitud.deudas)
    cuota_est = calcular_cuota_estimada(solicitud.monto_solicitado, solicitud.plazo_meses)
    aprobado = es_aprobado(solicitud.score_buro, cuota_est, capacidad)
    tasa = asignar_tasa(aprobado, solicitud.es_socio_vip)
    cuota = calcular_cuota_mensual(solicitud.monto_solicitado, solicitud.plazo_meses, tasa)

    return DictamenCredito(
        cedula=solicitud.cedula,
        aprobado=aprobado,
        cuota_mensual=cuota,
        tasa_aplicada=tasa,
        fecha=solicitud.fecha,
    )


# =============================================================================
# CAPA 3: ACCIONES (efectos volátiles, empujados a los límites)
# =============================================================================

# --- Acciones de ENTRADA (leer estado) ---------------------------------------

def leer_cliente(db: Dict[str, Cliente], cedula: str) -> Cliente:
    """ACCIÓN: lectura de la base de datos (depende de estado externo)."""
    cliente = db.get(cedula)
    if cliente is None:
        raise ValueError("Cliente no encontrado")
    return cliente


def consultar_api_buro(cedula: str) -> int:
    """ACCIÓN: llamada a servicio externo (resultado variable)."""
    return random.choice([580, 720, 810])


def obtener_fecha_actual() -> str:
    """ACCIÓN: depende del reloj del sistema."""
    return datetime.date.today().isoformat()


# --- Acciones de SALIDA (escribir estado) ------------------------------------

def guardar_ultima_evaluacion(db: Dict[str, Cliente], cliente: Cliente, fecha: str) -> None:
    """ACCIÓN: escribe en la BD. No muta el objeto Cliente: guarda una copia nueva."""
    db[cliente.cedula] = replace(cliente, ultima_evaluacion=fecha)


def registrar_auditoria(historial: List[DictamenCredito], dictamen: DictamenCredito) -> None:
    """ACCIÓN: persistencia en el log de auditoría."""
    historial.append(dictamen)


def imprimir_log(cliente: Cliente, dictamen: DictamenCredito) -> None:
    """ACCIÓN: escribe en consola."""
    print(f"[LOG {dictamen.fecha}] Solicitud procesada para {cliente.nombre}: {dictamen.aprobado}")


# --- ORQUESTADOR (función frontera) ------------------------------------------

def ejecutar_flujo_credito(
    cedula: str,
    monto_solicitado: float,
    plazo_meses: int,
    db: Dict[str, Cliente],
    historial: List[DictamenCredito],
    buro: Callable[[str], int] = consultar_api_buro,
    reloj: Callable[[], str] = obtener_fecha_actual,
) -> DictamenCredito:
    """
    Frontera del sistema. Flujo estricto:
        1) LEER ESTADO      (BD, API de buró, reloj)
        2) CALCULAR DECISIÓN (núcleo puro: evaluar_solicitud)
        3) ESCRIBIR ESTADO  (BD, auditoría, log)
    """
    # 1) LEER ESTADO ----------------------------------------------------------
    cliente = leer_cliente(db, cedula)
    score = buro(cedula)
    fecha = reloj()

    # 2) CALCULAR DECISIÓN (puro) ---------------------------------------------
    solicitud = SolicitudEvaluacion(
        cedula=cedula,
        monto_solicitado=monto_solicitado,
        plazo_meses=plazo_meses,
        ingresos=cliente.ingresos,
        deudas=cliente.deudas,
        es_socio_vip=cliente.es_socio_vip,
        score_buro=score,
        fecha=fecha,
    )
    dictamen = evaluar_solicitud(solicitud)

    # 3) ESCRIBIR ESTADO ------------------------------------------------------
    guardar_ultima_evaluacion(db, cliente, fecha)
    registrar_auditoria(historial, dictamen)
    imprimir_log(cliente, dictamen)
    return dictamen


# --- Demostración ------------------------------------------------------------
if __name__ == "__main__":
    DB: Dict[str, Cliente] = {
        "0912345678": Cliente("0912345678", "Ana Torres", 1200.0, 300.0, True),
        "0987654321": Cliente("0987654321", "Carlos Ruiz", 650.0, 400.0, False),
    }
    HISTORIAL: List[DictamenCredito] = []
    print(ejecutar_flujo_credito("0912345678", 3000.0, 12, DB, HISTORIAL))
