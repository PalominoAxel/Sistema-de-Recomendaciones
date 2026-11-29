import unittest

from modelos import (CLIENTES_DISPONIBLES, Cliente, ClienteNuevo, ClientePremium,
                     ClienteRegular, Cotizacion, Producto, Recomendacion)


class TestProducto(unittest.TestCase):
    def test_precio_final_por_defecto_es_el_precio(self):
        p = Producto(1, "laptop_hp", "electronica", "laptop", 1200.0, 5)
        self.assertEqual(p.precio_final, 1200.0)
        self.assertEqual(p.descuento, 0.0)

    def test_precio_final_explicito_se_respeta(self):
        p = Producto(1, "laptop_hp", "electronica", "laptop", 1200.0, 5,
                     descuento=0.15, precio_final=1020.0)
        self.assertEqual(p.precio_final, 1020.0)

    def test_nombre_legible(self):
        p = Producto(1, "laptop_hp", "electronica", "laptop", 1200.0, 5)
        self.assertEqual(p.nombre_legible, "Laptop Hp")


class TestClientes(unittest.TestCase):
    def test_herencia(self):
        for clase in (ClienteRegular, ClientePremium, ClienteNuevo):
            self.assertTrue(issubclass(clase, Cliente))

    def test_tipos(self):
        self.assertEqual(ClienteRegular("a").tipo, "regular")
        self.assertEqual(ClientePremium("a").tipo, "premium")
        self.assertEqual(ClienteNuevo("a").tipo, "nuevo")

    def test_polimorfismo_beneficio(self):
        beneficios = {c("a").beneficio() for c in CLIENTES_DISPONIBLES.values()}
        self.assertEqual(len(beneficios), 3)  # cada subclase redefine el metodo

    def test_describir_incluye_nombre_y_tipo(self):
        texto = ClientePremium("Ana").describir()
        self.assertIn("Ana", texto)
        self.assertIn("premium", texto)

    def test_catalogo_de_clientes(self):
        self.assertEqual(set(CLIENTES_DISPONIBLES), {"1", "2", "3"})


class TestCotizacionYRecomendacion(unittest.TestCase):
    def test_ahorro(self):
        c = Cotizacion(catalogo=[], lineas=[], subtotal=1200.0, total=1020.0, hechos_prolog=[])
        self.assertAlmostEqual(c.ahorro, 180.0)

    def test_resumen_con_y_sin_accesorios(self):
        p = Producto(1, "laptop_hp", "electronica", "laptop", 1200.0, 5)
        self.assertIn("mouse", Recomendacion(p, accesorios=["mouse"]).resumen())
        self.assertIn("ninguno", Recomendacion(p).resumen())

    def test_listas_por_defecto_no_se_comparten(self):
        p = Producto(1, "x", "c", "s", 1.0, 1)
        a, b = Recomendacion(p), Recomendacion(p)
        a.accesorios.append("mouse")
        self.assertEqual(b.accesorios, [])


if __name__ == "__main__":
    unittest.main()
