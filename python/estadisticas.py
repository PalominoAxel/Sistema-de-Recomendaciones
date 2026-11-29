"""Estadisticas del catalogo con NumPy.

Reemplaza al array.array de main.py: NumPy permite operar sobre todos
los precios de una vez (vectorizacion) sin escribir bucles.
"""

from collections import namedtuple

import numpy as np

# Tupla con nombre: devuelve varios valores relacionados a la vez.
ResumenPrecios = namedtuple("ResumenPrecios", "minimo maximo promedio mediana desviacion")


def vector_precios(catalogo, final: bool = False) -> np.ndarray:
    """Arreglo float64 con el precio (o precio_final) de cada producto."""
    return np.array([p.precio_final if final else p.precio for p in catalogo], dtype=float)


def resumen_precios(catalogo, final: bool = False) -> ResumenPrecios:
    precios = vector_precios(catalogo, final)
    if precios.size == 0:
        return ResumenPrecios(0.0, 0.0, 0.0, 0.0, 0.0)
    return ResumenPrecios(
        precios.min(), precios.max(), precios.mean(), np.median(precios), precios.std()
    )


def texto_resumen(catalogo, final: bool = False) -> str:
    if not catalogo:
        return "catalogo vacio"
    r = resumen_precios(catalogo, final)
    return (f"min=${r.minimo:.2f}  max=${r.maximo:.2f}  promedio=${r.promedio:.2f}  "
            f"mediana=${r.mediana:.2f}  desv=${r.desviacion:.2f}")


def mas_caros(catalogo, n: int = 3) -> list:
    """Los n productos mas caros (argsort de NumPy, de mayor a menor)."""
    orden = np.argsort(vector_precios(catalogo))[::-1][:n]
    return [catalogo[i] for i in orden]


def ahorro_por_producto(catalogo) -> np.ndarray:
    """Ahorro unitario = precio - precio_final, de todo el catalogo a la vez."""
    return vector_precios(catalogo) - vector_precios(catalogo, final=True)


def total_vectorizado(precios_unitarios, cantidades) -> float:
    """Total del carrito como producto punto precios . cantidades."""
    return float(np.dot(np.asarray(precios_unitarios, dtype=float),
                        np.asarray(cantidades, dtype=float)))


def promedio_por_categoria(catalogo) -> dict:
    """{categoria: precio promedio}, usando mascaras booleanas de NumPy."""
    precios = vector_precios(catalogo)
    categorias = np.array([p.categoria for p in catalogo])
    return {str(c): float(precios[categorias == c].mean()) for c in np.unique(categorias)}
