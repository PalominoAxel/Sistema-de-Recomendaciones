import unittest

import numpy as np

from similitud import MotorSimilitud
from tests.datos import catalogo_prueba, red_prueba


class TestSimilitud(unittest.TestCase):
    def setUp(self):
        self.catalogo = catalogo_prueba()
        self.motor = MotorSimilitud(self.catalogo, red_prueba())
        self.por_nombre = {p.nombre: p for p in self.catalogo}

    def test_forma_de_matrices(self):
        n = len(self.catalogo)
        self.assertEqual(self.motor.similitud.shape, (n, n))
        # una columna por caracteristica + 1 de precio normalizado
        self.assertEqual(self.motor.matriz.shape, (n, len(self.motor.columnas) + 1))

    def test_similitud_simetrica_y_diagonal_uno(self):
        s = self.motor.similitud
        np.testing.assert_allclose(s, s.T)
        np.testing.assert_allclose(np.diag(s), 1.0)

    def test_valores_en_rango(self):
        self.assertTrue(np.all(self.motor.similitud <= 1.0 + 1e-9))
        self.assertTrue(np.all(self.motor.similitud >= -1e-9))

    def test_herencia_genera_caracteristicas(self):
        # laptop hereda de electronica y de producto
        for f in ("es:laptop", "es:electronica", "prop:portatil",
                  "prop:requiere_electricidad", "prop:tiene_precio", "acc:mouse"):
            self.assertIn(f, self.motor.columnas)

    def test_hermanos_son_los_mas_parecidos(self):
        hp = self.por_nombre["laptop_hp"]
        mejor, puntaje = self.motor.parecidos(hp, 1)[0]
        self.assertEqual(mejor.nombre, "laptop_dell")
        self.assertAlmostEqual(puntaje, 1.0)

    def test_parecidos_excluye_al_propio_y_respeta_n(self):
        hp = self.por_nombre["laptop_hp"]
        resultado = self.motor.parecidos(hp, 3)
        self.assertEqual(len(resultado), 3)
        self.assertNotIn(hp, [p for p, _ in resultado])
        puntajes = [s for _, s in resultado]
        self.assertEqual(puntajes, sorted(puntajes, reverse=True))

    def test_misma_categoria_supera_a_otra_categoria(self):
        hp = self.por_nombre["laptop_hp"]
        orden = [p.nombre for p, _ in self.motor.parecidos(hp, 4)]
        self.assertLess(orden.index("tv_lg"), orden.index("camisa_polo"))

    def test_para_carrito_no_repite_lo_que_ya_esta(self):
        hp = self.por_nombre["laptop_hp"]
        resultado = self.motor.para_carrito([hp.id], 2)
        self.assertEqual(resultado[0][0].nombre, "laptop_dell")
        self.assertNotIn(hp.id, [p.id for p, _ in resultado])

    def test_para_carrito_vacio(self):
        self.assertEqual(self.motor.para_carrito([]), [])
        self.assertEqual(self.motor.para_carrito([999]), [])

    def test_precios_iguales_no_rompen_la_normalizacion(self):
        catalogo = [p for p in catalogo_prueba() if p.precio == 1200.0]
        motor = MotorSimilitud(catalogo, red_prueba())  # rango de precios = 0
        self.assertFalse(np.isnan(motor.similitud).any())


if __name__ == "__main__":
    unittest.main()
