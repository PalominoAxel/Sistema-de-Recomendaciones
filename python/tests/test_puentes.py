"""Pruebas de los analizadores de texto de los puentes (sin ejecutar
Scala ni Prolog): se alimentan con salidas de ejemplo."""

import unittest
from unittest import mock

from base import MotorExterno
from prolog_bridge import PATRON_ES_UN, MotorPrologo
from scala_bridge import MotorScala

SALIDA_SCALA = """\
Producto(1, laptop_hp, electronica, laptop, 1200.0, 5)
Producto(2, tv_lg, electronica, television, 800.0, 0)
PRODUCTOS ENTRE 100 Y 900
Producto(2, tv_lg, electronica, television, 800.0, 0)
PRECIO:1:0.15:1020.0
PRECIO:2:0.15:680.0
ITEM:1:2:1020.0:2040.0
SUBTOTAL:2400.0
TOTAL CARRITO: $2040.00
HECHOS PROLOG GENERADOS
es_un(laptop_hp, laptop).
es_un(tv_lg, television).
"""


class TestParseoScala(unittest.TestCase):
    def test_catalogo_no_cuenta_el_bloque_filtrado(self):
        catalogo = MotorScala.extraer_catalogo(SALIDA_SCALA)
        self.assertEqual([p.nombre for p in catalogo], ["laptop_hp", "tv_lg"])
        self.assertEqual(catalogo[0].precio, 1200.0)
        self.assertEqual(catalogo[1].stock, 0)

    def test_total(self):
        self.assertEqual(MotorScala.extraer_total_carrito(SALIDA_SCALA), 2040.0)

    def test_total_con_coma_decimal(self):
        self.assertEqual(MotorScala.extraer_total_carrito("TOTAL CARRITO: 10,5"), 10.5)

    def test_total_ausente(self):
        with self.assertRaises(ValueError):
            MotorScala.extraer_total_carrito("sin total")

    def test_hechos_prolog(self):
        self.assertEqual(MotorScala.extraer_hechos_prolog(SALIDA_SCALA),
                         ["es_un(laptop_hp, laptop).", "es_un(tv_lg, television)."])

    def test_cotizar_completo_con_motor_simulado(self):
        with mock.patch.object(MotorScala, "ejecutar", return_value=SALIDA_SCALA):
            cot = MotorScala().cotizar("premium", "Ana", {1: 2})
        self.assertEqual(cot.total, 2040.0)
        self.assertAlmostEqual(cot.ahorro, 360.0)
        self.assertEqual(cot.catalogo[0].precio_final, 1020.0)
        self.assertEqual(cot.catalogo[0].descuento, 0.15)
        self.assertEqual(cot.lineas[0].cantidad, 2)
        self.assertEqual(len(cot.hechos_prolog), 2)


class TestParseoProlog(unittest.TestCase):
    def test_parsear_salida(self):
        salida = ("PRODUCTO:laptop_hp\nCATEGORIA:laptop\nCATEGORIA:electronica\n"
                  "PROPIEDAD:portatil\nACCESORIO:mouse\nACCESORIO:audifonos\nruido sin dos puntos\n")
        r = MotorPrologo._parsear_salida(salida)
        self.assertEqual(r["producto"], "laptop_hp")
        self.assertEqual(r["categorias"], ["laptop", "electronica"])
        self.assertEqual(r["propiedades"], ["portatil"])
        self.assertEqual(r["accesorios"], ["mouse", "audifonos"])

    def test_patron_es_un_solo_hechos(self):
        self.assertTrue(PATRON_ES_UN.match("es_un(laptop_hp, laptop)."))
        self.assertIsNone(PATRON_ES_UN.match("    es_un(X, Y)."))  # uso en una regla


class TestMotorExterno(unittest.TestCase):
    def test_ejecutar_base_no_implementado(self):
        with self.assertRaises(NotImplementedError):
            MotorExterno().ejecutar()

    def test_ejecutable_inexistente(self):
        class Falso(MotorExterno):
            nombre_ejecutable = "no_existe_este_programa_xyz"

        with self.assertRaises(FileNotFoundError):
            Falso().localizar_ejecutable()

    def test_herencia_de_motores(self):
        self.assertTrue(issubclass(MotorScala, MotorExterno))
        self.assertTrue(issubclass(MotorPrologo, MotorExterno))


if __name__ == "__main__":
    unittest.main()
