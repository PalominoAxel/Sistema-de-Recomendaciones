"""Pruebas de integracion: ejecutan Scala y Prolog de verdad (tardan unos
segundos). Se omiten solos si scala-cli o swipl no estan instalados."""

import tempfile
import unittest
from pathlib import Path

from comparar import totales_por_tipo
from historial import Historial
from prolog_bridge import MotorPrologo
from scala_bridge import MotorScala
from similitud import MotorSimilitud


def _disponible(motor) -> bool:
    try:
        motor.localizar_ejecutable()
        return True
    except FileNotFoundError:
        return False


@unittest.skipUnless(_disponible(MotorScala()) and _disponible(MotorPrologo()),
                     "scala-cli y swipl son necesarios")
class TestIntegracion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scala = MotorScala()
        cls.cot = cls.scala.cotizar("premium", "Prueba", {1: 2})
        cls.prolog = MotorPrologo()
        cls.prolog.construir_base_conocimiento(cls.cot.hechos_prolog)

    def test_scala_catalogo_y_total(self):
        self.assertEqual(len(self.cot.catalogo), 21)
        self.assertEqual(len(self.cot.hechos_prolog), 32)
        primero = self.cot.catalogo[0]
        self.assertEqual(self.cot.lineas[0].cantidad, 2)
        self.assertAlmostEqual(self.cot.total, self.cot.lineas[0].precio_unitario * 2)
        self.assertAlmostEqual(self.cot.subtotal, primero.precio * 2)
        self.assertGreater(self.cot.ahorro, 0)

    def test_scala_descuento_depende_del_tipo(self):
        regular = self.scala.cotizar("regular", "x", {1: 1}).total
        premium = self.scala.cotizar("premium", "x", {1: 1}).total
        self.assertLess(premium, regular)

    def test_totales_por_tipo_reales(self):
        r = totales_por_tipo(lambda tipo: self.scala.cotizar(tipo, "x", {1: 1}))
        self.assertLess(r["premium"][1], r["regular"][1])
        self.assertGreaterEqual(r["regular"][2], 0.0)

    def test_prolog_consultar_producto(self):
        datos = self.prolog.consultar_producto("laptop_hp")
        self.assertEqual(datos["producto"], "laptop_hp")
        self.assertEqual(datos["categorias"][:2], ["laptop", "electronica"])
        self.assertIn("portatil", datos["propiedades"])
        self.assertIn("mouse", datos["accesorios"])

    def test_prolog_red_completa(self):
        red = self.prolog.exportar_red()
        self.assertEqual(len(red["ES_UN"]), 35)
        self.assertIn(("laptop", "mouse"), red["COMPATIBLE"])

    def test_pipeline_completo_con_similitud_e_historial(self):
        motor = MotorSimilitud(self.cot.catalogo, self.prolog.exportar_red())
        mejor, _ = motor.parecidos(self.cot.catalogo[0], 1)[0]
        self.assertEqual(mejor.subtipo, self.cot.catalogo[0].subtipo)
        with tempfile.TemporaryDirectory() as tmp:
            h = Historial(Path(tmp) / "h.json")
            h.registrar("Prueba", "premium", self.cot)
            self.assertAlmostEqual(h.resumen()["gastado"], self.cot.total)


if __name__ == "__main__":
    unittest.main()
