"""
test_credito_funcional.py
Pruebas del NÚCLEO DE CÁLCULOS PUROS (unittest; también ejecutable con pytest).
Sin mocks, stubs ni parches: no hay BD, red ni reloj. Solo datos de entrada
y verificación exacta de la salida.

Ejecutar:  python -m unittest -v      (o)      pytest -v
"""
import dataclasses
import unittest

from credito_funcional import (
    DictamenCredito,
    SolicitudEvaluacion,
    asignar_tasa,
    calcular_capacidad_pago,
    calcular_cuota_estimada,
    es_aprobado,
    evaluar_solicitud,
)

FECHA = "2026-12-06"  # la fecha es un simple dato de entrada


def solicitud(**cambios) -> SolicitudEvaluacion:
    """Fábrica de datos de prueba (función pura; base: cliente VIP solvente)."""
    base = dict(
        cedula="0912345678",
        monto_solicitado=3000.0,
        plazo_meses=12,
        ingresos=1200.0,
        deudas=300.0,
        es_socio_vip=True,
        score_buro=720,
        fecha=FECHA,
    )
    base.update(cambios)
    return SolicitudEvaluacion(**base)


class TestEscenariosDeNegocio(unittest.TestCase):
    """Los 4 escenarios exigidos por la tarea."""

    def test_aprobada_con_tasa_vip(self):
        # capacidad = (1200-300)*0.40 = 360 ; cuota estimada = 250*1.12 = 280 <= 360
        d = evaluar_solicitud(solicitud())
        self.assertEqual(d, DictamenCredito("0912345678", True, 272.5, 0.09, FECHA))

    def test_aprobada_tasa_estandar(self):
        # no VIP: capacidad = 320 ; cuota estimada = 200*1.12 = 224 <= 320
        d = evaluar_solicitud(solicitud(
            es_socio_vip=False, ingresos=1000.0, deudas=200.0, monto_solicitado=2400.0))
        self.assertEqual(d, DictamenCredito("0912345678", True, 224.0, 0.12, FECHA))

    def test_rechazada_por_score_insuficiente(self):
        d = evaluar_solicitud(solicitud(score_buro=580))
        self.assertFalse(d.aprobado)
        self.assertEqual(d.tasa_aplicada, 0.12)   # rechazado => tasa estándar aunque sea VIP
        self.assertEqual(d.cuota_mensual, 280.0)

    def test_rechazada_por_capacidad_excedida(self):
        # capacidad = (650-400)*0.40 = 100 ; cuota estimada = 280 > 100
        d = evaluar_solicitud(solicitud(
            es_socio_vip=False, ingresos=650.0, deudas=400.0, score_buro=810))
        self.assertFalse(d.aprobado)
        self.assertEqual(d.tasa_aplicada, 0.12)
        self.assertEqual(d.cuota_mensual, 280.0)


class TestCasosLimite(unittest.TestCase):
    def test_limite_score_650_aprueba_y_649_rechaza(self):
        self.assertTrue(es_aprobado(650, 100.0, 360.0))
        self.assertFalse(es_aprobado(649, 100.0, 360.0))

    def test_limite_cuota_igual_a_capacidad_aprueba(self):
        self.assertTrue(es_aprobado(700, 100.0, 100.0))
        self.assertFalse(es_aprobado(700, 100.01, 100.0))

    def test_plazo_invalido_lanza_error(self):
        with self.assertRaises(ValueError):
            evaluar_solicitud(solicitud(plazo_meses=0))


class TestPropiedadesFuncionales(unittest.TestCase):
    def test_determinismo_mismo_input_mismo_output(self):
        s = solicitud()
        resultados = {evaluar_solicitud(s) for _ in range(1000)}  # frozen => hashable
        self.assertEqual(len(resultados), 1)

    def test_inmutabilidad_de_los_datos(self):
        s = solicitud()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            s.monto_solicitado = 1.0  # type: ignore[misc]
        d = evaluar_solicitud(s)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            d.aprobado = False  # type: ignore[misc]

    def test_el_calculo_no_modifica_su_entrada(self):
        s = solicitud()
        copia = dataclasses.replace(s)
        evaluar_solicitud(s)
        self.assertEqual(s, copia)

    def test_funciones_auxiliares(self):
        self.assertEqual(calcular_capacidad_pago(1200.0, 300.0), 360.0)
        self.assertAlmostEqual(calcular_cuota_estimada(3000.0, 12), 280.0)
        self.assertEqual(asignar_tasa(True, True), 0.09)
        self.assertEqual(asignar_tasa(True, False), 0.12)
        self.assertEqual(asignar_tasa(False, True), 0.12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
