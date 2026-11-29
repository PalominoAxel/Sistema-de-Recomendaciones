"""Prueba de la interfaz Streamlit con streamlit.testing (AppTest): carga la
app real, hace clic en botones y comprueba que no haya excepciones.
Usa Scala y Prolog reales; el historial se redirige a un archivo temporal."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import historial
from prolog_bridge import MotorPrologo
from scala_bridge import MotorScala

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _disponible(motor) -> bool:
    try:
        motor.localizar_ejecutable()
        return True
    except FileNotFoundError:
        return False


@unittest.skipUnless(_disponible(MotorScala()) and _disponible(MotorPrologo()),
                     "scala-cli y swipl son necesarios")
class TestInterfaz(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest

        self._tmp = tempfile.TemporaryDirectory()
        ruta = Path(self._tmp.name) / "historial.json"
        patcher = mock.patch.object(historial, "ARCHIVO_HISTORIAL", ruta)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self._tmp.cleanup)
        self.at = AppTest.from_file(APP, default_timeout=300).run()

    def test_carga_sin_excepciones(self):
        self.assertEqual(len(self.at.exception), 0)
        self.assertEqual(len(self.at.tabs), 7)

    def test_busqueda_filtra_el_catalogo(self):
        self.at.text_input[1].set_value("laptop").run()  # [0]=nombre, [1]=buscar
        self.assertEqual(len(self.at.exception), 0)
        botones_agregar = [b for b in self.at.button if b.key and b.key.startswith("add")]
        self.assertEqual(len(botones_agregar), 3)  # 3 laptops

    def test_cambiar_cantidad_y_quitar(self):
        self.at.button(key="add1").click().run()
        self.at.number_input(key="cant1").set_value(4).run()
        self.assertEqual(len(self.at.session_state["carrito"]), 4)
        # agregar el mismo producto desde el catalogo no debe ser pisado por el widget
        self.at.button(key="add1").click().run()
        self.assertEqual(len(self.at.session_state["carrito"]), 5)
        self.assertEqual(self.at.number_input(key="cant1").value, 5)
        self.at.button(key="del1").click().run()
        self.assertEqual(len(self.at.session_state["carrito"]), 0)
        self.assertEqual(len(self.at.exception), 0)

    def test_agregar_y_vaciar_carrito(self):
        self.at.button(key="add1").click().run()
        self.assertEqual(len(self.at.session_state["carrito"]), 1)
        self.at.button(key="add1").click().run()
        self.assertEqual(len(self.at.session_state["carrito"]), 2)
        vaciar = [b for b in self.at.button if "Vaciar" in b.label][0]
        vaciar.click().run()
        self.assertEqual(len(self.at.session_state["carrito"]), 0)
        self.assertEqual(len(self.at.exception), 0)

    def test_flujo_completo_finalizar_compra(self):
        self.at.button(key="add1").click().run()
        calcular = [b for b in self.at.button if "Calcular total" in b.label][0]
        calcular.click().run()
        self.assertIsNotNone(self.at.session_state["cotizacion_final"])
        finalizar = [b for b in self.at.button if "Finalizar" in b.label][0]
        finalizar.click().run()
        self.assertEqual(len(self.at.exception), 0)
        self.assertEqual(len(self.at.session_state["carrito"]), 0)
        self.assertEqual(len(historial.Historial().cargar()), 1)

    def test_comparar_tipos_de_cliente(self):
        self.at.button(key="add1").click().run()
        comparar = [b for b in self.at.button if "Comparar tipos" in b.label][0]
        comparar.click().run()
        self.assertEqual(len(self.at.exception), 0)
        self.assertIn("comparacion_tipos", self.at.session_state)

    def test_lista_de_deseos(self):
        self.at.button(key="add1").click().run()
        deseo = [b for b in self.at.button if b.key and b.key.startswith("deseo_")][0]
        deseo.click().run()
        self.assertEqual(len(self.at.session_state["deseos"]), 1)


if __name__ == "__main__":
    unittest.main()
