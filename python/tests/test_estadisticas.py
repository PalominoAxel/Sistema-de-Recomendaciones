import unittest

import numpy as np

from estadisticas import (ahorro_por_producto, mas_caros, promedio_por_categoria,
                          resumen_precios, texto_resumen, total_vectorizado, vector_precios)
from tests.datos import catalogo_prueba


class TestEstadisticas(unittest.TestCase):
    def setUp(self):
        self.catalogo = catalogo_prueba()  # 1200, 1200, 800, 40, 100

    def test_vector_precios(self):
        v = vector_precios(self.catalogo)
        self.assertIsInstance(v, np.ndarray)
        self.assertEqual(v.dtype, np.float64)
        np.testing.assert_array_equal(v, [1200, 1200, 800, 40, 100])

    def test_resumen(self):
        r = resumen_precios(self.catalogo)
        self.assertEqual(r.minimo, 40.0)
        self.assertEqual(r.maximo, 1200.0)
        self.assertAlmostEqual(r.promedio, 668.0)
        self.assertEqual(r.mediana, 800.0)
        minimo, maximo, *_ = r  # desempaquetado de tupla
        self.assertEqual((minimo, maximo), (40.0, 1200.0))

    def test_resumen_vacio(self):
        self.assertEqual(resumen_precios([]).maximo, 0.0)
        self.assertEqual(texto_resumen([]), "catalogo vacio")

    def test_texto_resumen(self):
        self.assertIn("min=$40.00", texto_resumen(self.catalogo))

    def test_mas_caros(self):
        nombres = [p.nombre for p in mas_caros(self.catalogo, 3)]
        self.assertEqual(nombres[2], "tv_lg")
        self.assertEqual(set(nombres[:2]), {"laptop_hp", "laptop_dell"})

    def test_ahorro_por_producto(self):
        self.catalogo[0].precio_final = 1020.0
        ahorro = ahorro_por_producto(self.catalogo)
        self.assertAlmostEqual(ahorro[0], 180.0)
        self.assertEqual(ahorro[1:].sum(), 0.0)

    def test_total_vectorizado(self):
        self.assertAlmostEqual(total_vectorizado([10.5, 20], [2, 3]), 81.0)
        self.assertEqual(total_vectorizado([], []), 0.0)

    def test_promedio_por_categoria(self):
        prom = promedio_por_categoria(self.catalogo)
        self.assertAlmostEqual(prom["electronica"], (1200 + 1200 + 800) / 3)
        self.assertEqual(prom["ropa"], 40.0)
        self.assertEqual(prom["hogar"], 100.0)


if __name__ == "__main__":
    unittest.main()
