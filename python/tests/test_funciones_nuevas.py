import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from carrito import Carrito
from catalogo import aviso_stock, coincide, filtrar_catalogo, normalizar
from comparar import cotizacion_a_csv, tabla_comparacion, totales_por_tipo
from historial import Historial
from modelos import Cotizacion, LineaCarrito
from similitud import MotorSimilitud
from tests.datos import catalogo_prueba, red_prueba


class TestCatalogo(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_prueba()  # laptop_hp, laptop_dell, tv_lg(stock 0), camisa, silla

    def nombres(self, lista):
        return [p.nombre for p in lista]

    def test_normalizar(self):
        self.assertEqual(normalizar("  Lámpara_LED "), "lampara led")

    def test_busqueda_por_nombre_categoria_y_subtipo(self):
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, "laptop")), ["laptop_hp", "laptop_dell"])
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, "ropa")), ["camisa_polo"])
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, "SILLA")), ["silla_oficina"])

    def test_busqueda_con_varias_palabras_y_sin_resultados(self):
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, "laptop dell")), ["laptop_dell"])
        self.assertEqual(filtrar_catalogo(self.cat, "xyz"), [])
        self.assertTrue(coincide(self.cat[0], ""))

    def test_filtros(self):
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, categorias={"hogar"})), ["silla_oficina"])
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, rango=(0, 100))),
                         ["camisa_polo", "silla_oficina"])
        self.assertNotIn("tv_lg", self.nombres(filtrar_catalogo(self.cat, solo_stock=True)))

    def test_ordenes(self):
        asc = self.nombres(filtrar_catalogo(self.cat, orden="precio_asc"))
        self.assertEqual(asc[:2], ["camisa_polo", "silla_oficina"])
        desc = self.nombres(filtrar_catalogo(self.cat, orden="precio_desc"))
        self.assertEqual(desc[-1], "camisa_polo")
        self.assertEqual(self.nombres(filtrar_catalogo(self.cat, orden="nombre"))[0], "camisa_polo")
        # estable: los empates (1200) conservan el orden original
        self.assertEqual(desc[:2], ["laptop_hp", "laptop_dell"])

    def test_orden_por_descuento(self):
        self.cat[3].descuento = 0.2
        self.assertEqual(filtrar_catalogo(self.cat, orden="descuento")[0].nombre, "camisa_polo")

    def test_aviso_stock(self):
        hp, dell, tv = self.cat[0], self.cat[1], self.cat[2]
        self.assertEqual(aviso_stock(hp), "ok")        # 5
        self.assertEqual(aviso_stock(self.cat[4]), "poco")  # 2
        self.assertEqual(aviso_stock(tv), "agotado")   # 0
        self.assertEqual(aviso_stock(dell, umbral=3), "poco")


def cotizacion_prueba():
    cat = catalogo_prueba()
    hp = cat[0]
    hp.precio_final = 1020.0
    linea = LineaCarrito(hp, 2, 1020.0, 2040.0)
    return Cotizacion(catalogo=cat, lineas=[linea], subtotal=2400.0, total=2040.0, hechos_prolog=[])


class TestHistorial(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ruta = Path(self._tmp.name) / "historial.json"
        self.h = Historial(self.ruta)

    def tearDown(self):
        self._tmp.cleanup()

    def test_sin_archivo(self):
        self.assertEqual(self.h.cargar(), [])
        self.assertEqual(self.h.resumen()["compras"], 0)

    def test_registrar_y_cargar(self):
        compra = self.h.registrar("Ana", "premium", cotizacion_prueba(), {"mouse", "cojin"})
        self.assertEqual(compra["total"], 2040.0)
        self.assertEqual(compra["ahorro"], 360.0)
        self.assertEqual(compra["lista_deseos"], ["cojin", "mouse"])
        cargadas = self.h.cargar()
        self.assertEqual(len(cargadas), 1)
        self.assertEqual(cargadas[0]["lineas"][0]["producto"], "laptop_hp")

    def test_persiste_como_json_valido_con_tildes(self):
        self.h.registrar("José", "nuevo", cotizacion_prueba())
        self.assertEqual(json.loads(self.ruta.read_text(encoding="utf-8"))[0]["cliente"], "José")

    def test_acumula_y_resume_con_numpy(self):
        self.h.registrar("Ana", "premium", cotizacion_prueba())
        self.h.registrar("Ana", "premium", cotizacion_prueba())
        r = self.h.resumen()
        self.assertEqual(r["compras"], 2)
        self.assertEqual(r["gastado"], 4080.0)
        self.assertEqual(r["ahorrado"], 720.0)
        self.assertEqual(r["promedio"], 2040.0)

    def test_archivo_danado_no_rompe(self):
        self.ruta.write_text("{ esto no es json", encoding="utf-8")
        self.assertEqual(self.h.cargar(), [])
        self.ruta.write_text('{"no": "una lista"}', encoding="utf-8")
        self.assertEqual(self.h.cargar(), [])

    def test_limpiar(self):
        self.h.registrar("Ana", "premium", cotizacion_prueba())
        self.h.limpiar()
        self.assertEqual(self.h.cargar(), [])
        self.h.limpiar()  # repetir no debe fallar


class TestComparar(unittest.TestCase):
    def test_totales_por_tipo_con_cotizador_simulado(self):
        descuentos = {"regular": 0.0, "premium": 0.15, "nuevo": 0.05}

        def falso(tipo):
            total = 1000 * (1 - descuentos[tipo])
            return Cotizacion([], [], 1000.0, total, [])

        r = totales_por_tipo(falso)
        self.assertEqual(list(r), ["regular", "premium", "nuevo"])
        self.assertEqual(r["premium"], (1000.0, 850.0, 150.0))
        self.assertEqual(r["regular"][2], 0.0)

    def test_tabla_comparacion(self):
        a, b = catalogo_prueba()[:2]
        datos = {p.nombre: {"categorias": ["laptop", "electronica"], "propiedades": ["portatil"],
                            "accesorios": []} for p in (a, b)}
        filas = tabla_comparacion([a, b], datos)
        por_titulo = {f["Característica"]: f for f in filas}
        self.assertEqual(por_titulo["Precio"]["laptop_hp"], "$1,200.00")
        self.assertEqual(por_titulo["Herencia"]["laptop_dell"], "laptop → electronica")
        self.assertEqual(por_titulo["Accesorios"]["laptop_hp"], "-")

    def test_csv(self):
        texto = cotizacion_a_csv(cotizacion_prueba(), "Ana", "premium", {"mouse"})
        self.assertIn("laptop_hp,2,1020.00,2040.00", texto)
        self.assertIn("TOTAL,2040.00", texto)
        self.assertIn("ahorro,360.00", texto)
        self.assertIn("lista_deseos_accesorios,mouse", texto)


class TestSimilitudExtra(unittest.TestCase):
    def test_entre_y_submatriz(self):
        cat = catalogo_prueba()
        motor = MotorSimilitud(cat, red_prueba())
        self.assertAlmostEqual(motor.entre(cat[0], cat[1]), 1.0)
        sub = motor.submatriz([cat[0], cat[3]])
        self.assertEqual(sub.shape, (2, 2))
        self.assertAlmostEqual(sub[0, 1], motor.entre(cat[0], cat[3]))
        np.testing.assert_allclose(np.diag(sub), 1.0)


class TestCarritoYDeseos(unittest.TestCase):
    def test_vaciar_deja_total_en_cero(self):
        cat = catalogo_prueba()
        c = Carrito()
        c.agregar(cat[0])
        c.vaciar()
        self.assertEqual(c.total_local({p.id: p for p in cat}), 0.0)


if __name__ == "__main__":
    unittest.main()
