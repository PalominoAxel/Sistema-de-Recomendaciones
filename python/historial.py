"""Historial de compras persistido en un archivo JSON.

Cada compra es un diccionario; el historial completo es una lista de
diccionarios guardada con el modulo json.
"""

import json
from datetime import datetime
from pathlib import Path

ARCHIVO_HISTORIAL = Path(__file__).resolve().parent / "historial.json"


class Historial:
    def __init__(self, ruta=None):
        self.ruta = Path(ruta or ARCHIVO_HISTORIAL)

    def cargar(self) -> list:
        """Lista de compras; si el archivo no existe o esta danado, []."""
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        return datos if isinstance(datos, list) else []

    def registrar(self, cliente: str, tipo: str, cotizacion, deseos=()) -> dict:
        """Guarda la compra descrita por una Cotizacion y la devuelve."""
        compra = {
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cliente": cliente,
            "tipo": tipo,
            "lineas": [
                {
                    "producto": linea.producto.nombre,
                    "cantidad": linea.cantidad,
                    "precio_unitario": linea.precio_unitario,
                    "subtotal": linea.subtotal,
                }
                for linea in cotizacion.lineas
            ],
            "subtotal": cotizacion.subtotal,
            "total": cotizacion.total,
            "ahorro": round(cotizacion.ahorro, 2),
            "lista_deseos": sorted(deseos),
        }
        compras = self.cargar()
        compras.append(compra)
        self.ruta.write_text(json.dumps(compras, indent=2, ensure_ascii=False),
                             encoding="utf-8")
        return compra

    def limpiar(self) -> None:
        self.ruta.unlink(missing_ok=True)

    def resumen(self) -> dict:
        """Estadisticas del historial calculadas con NumPy."""
        import numpy as np

        compras = self.cargar()
        if not compras:
            return {"compras": 0, "gastado": 0.0, "ahorrado": 0.0, "promedio": 0.0}
        totales = np.array([c["total"] for c in compras], dtype=float)
        ahorros = np.array([c.get("ahorro", 0.0) for c in compras], dtype=float)
        return {
            "compras": len(compras),
            "gastado": float(totales.sum()),
            "ahorrado": float(ahorros.sum()),
            "promedio": float(totales.mean()),
        }
