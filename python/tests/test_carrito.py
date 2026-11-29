import unittest

from carrito import Carrito, StockInsuficiente
from tests.datos import catalogo_prueba


class TestCarrito(unittest.TestCase):
    def setUp(self):
        self.catalogo = catalogo_prueba()
        self.hp, self.dell, self.tv = self.catalogo[0], self.catalogo[1], self.catalogo[2]
        self.carrito = Carrito()

    def test_nuevo_esta_vacio(self):
        self.assertFalse(self.carrito)
        self.assertEqual(len(self.carrito), 0)

    def test_agregar_acumula_cantidad(self):
        self.assertEqual(self.carrito.agregar(self.hp), 1)
        self.assertEqual(self.carrito.agregar(self.hp), 2)
        self.assertEqual(self.carrito.cantidad(self.hp.id), 2)

    def test_len_cuenta_unidades(self):
        self.carrito.agregar(self.hp, 2)
        self.carrito.agregar(self.dell)
        self.assertEqual(len(self.carrito), 3)

    def test_stock_insuficiente(self):
        self.carrito.agregar(self.dell, 3)  # stock = 3
        with self.assertRaises(StockInsuficiente):
            self.carrito.agregar(self.dell)
        self.assertEqual(self.carrito.cantidad(self.dell.id), 3)  # no cambio

    def test_producto_agotado(self):
        with self.assertRaises(StockInsuficiente):
            self.carrito.agregar(self.tv)  # stock = 0
        self.assertNotIn(self.tv.id, self.carrito)

    def test_iterar_y_contener(self):
        self.carrito.agregar(self.hp, 2)
        self.assertEqual(list(self.carrito), [(self.hp.id, 2)])
        self.assertIn(self.hp.id, self.carrito)

    def test_iterar_permite_modificar(self):
        self.carrito.agregar(self.hp)
        for id_, _ in self.carrito:
            self.carrito.quitar(id_)
        self.assertFalse(self.carrito)

    def test_fijar(self):
        self.carrito.fijar(1, 4)
        self.assertEqual(self.carrito.cantidad(1), 4)
        self.carrito.fijar(1, 0)
        self.assertNotIn(1, self.carrito)

    def test_vaciar_y_quitar_inexistente(self):
        self.carrito.agregar(self.hp)
        self.carrito.quitar(999)  # no debe fallar
        self.carrito.vaciar()
        self.assertFalse(self.carrito)

    def test_como_dict_es_una_copia(self):
        self.carrito.agregar(self.hp)
        d = self.carrito.como_dict()
        d[1] = 99
        self.assertEqual(self.carrito.cantidad(1), 1)

    def test_total_local(self):
        self.carrito.agregar(self.hp, 2)
        self.carrito.agregar(self.dell)
        por_id = {p.id: p for p in self.catalogo}
        self.assertAlmostEqual(self.carrito.total_local(por_id), 3600.0)

    def test_total_local_vacio(self):
        self.assertEqual(self.carrito.total_local({}), 0.0)


if __name__ == "__main__":
    unittest.main()
