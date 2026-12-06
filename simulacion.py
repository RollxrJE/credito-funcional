import datetime
import random

# Simulación de estado global / infraestructura externa
DB_CLIENTES = {
    "0912345678": {"nombre": "Ana Torres", "ingresos": 1200.0, "deudas": 300.0, "es_socio_vip": True},
    "0987654321": {"nombre": "Carlos Ruiz", "ingresos": 650.0, "deudas": 400.0, "es_socio_vip": False},
}
HISTORIAL_AUDITORIA = []

def consultar_api_buro(cedula: str) -> int:
    """Simula latencia y respuesta variable de un servicio externo."""
    return random.choice([580, 720, 810])

def procesar_solicitud_credito(cedula: str, monto_solicitado: float, plazo_meses: int) -> dict:
    # 1. Lectura de BD
    cliente = DB_CLIENTES.get(cedula)
    if not cliente:
        raise ValueError("Cliente no encontrado")

    # 2. Llamada a API externa y dependencia del reloj del sistema
    score_buro = consultar_api_buro(cedula)
    hoy = datetime.date.today()

    # 3. Lógica de negocio mezclada con efectos y mutación
    capacidad_pago = (cliente["ingresos"] - cliente["deudas"]) * 0.40
    cuota_estimada = (monto_solicitado / plazo_meses) * 1.12  # 12% interés plano

    aprobado = (score_buro >= 650) and (cuota_estimada <= capacidad_pago)
    tasa_final = 0.09 if (aprobado and cliente["es_socio_vip"]) else 0.12

    # Mutación directa del estado externo
    cliente["ultima_evaluacion"] = hoy.isoformat()

    resultado = {
        "cedula": cedula,
        "aprobado": aprobado,
        "cuota_mensual": round((monto_solicitado / plazo_meses) * (1 + tasa_final), 2),
        "tasa_aplicada": tasa_final,
        "fecha": hoy.isoformat(),
    }

    # 4. Escritura en log / persistencia
    HISTORIAL_AUDITORIA.append(resultado)
    print(f"[LOG {hoy}] Solicitud procesada para {cliente['nombre']}: {aprobado}")
    return resultado