"""Recomendacion numerica por similitud coseno (NumPy).

Complementa a Prolog: Prolog razona con reglas (herencia, accesorios);
aqui cada producto es un vector y "parecido" = angulo pequeno entre
vectores. Las caracteristicas de cada producto salen de la misma red
semantica que exporta Prolog (es_un, propiedad, compatible), mas el
precio normalizado para distinguir productos del mismo subtipo.
"""

import numpy as np


def _ancestros(nodo: str, padres: dict) -> set:
    visto, pendientes = set(), [nodo]
    while pendientes:
        for padre in padres.get(pendientes.pop(), ()):
            if padre not in visto:
                visto.add(padre)
                pendientes.append(padre)
    return visto


class MotorSimilitud:
    def __init__(self, catalogo, red: dict, peso_precio: float = 1.0):
        self.catalogo = list(catalogo)
        padres = {}
        for hijo, padre in red["ES_UN"]:
            padres.setdefault(hijo, []).append(padre)
        propiedades, accesorios = {}, {}
        for origen, prop in red["PROPIEDAD"]:
            propiedades.setdefault(origen, set()).add(prop)
        for origen, acc in red["COMPATIBLE"]:
            accesorios.setdefault(origen, set()).add(acc)

        # Caracteristicas de un producto: sus ancestros, y las propiedades y
        # accesorios del producto y de todos sus ancestros (herencia).
        caracteristicas = []
        for p in self.catalogo:
            nodos = {p.nombre} | _ancestros(p.nombre, padres)
            feats = {f"es:{a}" for a in nodos - {p.nombre}}
            for n in nodos:
                feats |= {f"prop:{x}" for x in propiedades.get(n, ())}
                feats |= {f"acc:{x}" for x in accesorios.get(n, ())}
            caracteristicas.append(feats)

        self.columnas = sorted(set().union(*caracteristicas)) if caracteristicas else []
        indice = {c: j for j, c in enumerate(self.columnas)}
        # Matriz producto x caracteristica (0/1).
        self.matriz = np.zeros((len(self.catalogo), len(self.columnas)))
        for i, feats in enumerate(caracteristicas):
            for f in feats:
                self.matriz[i, indice[f]] = 1.0

        # Columna extra: precio normalizado a [0, 1] (min-max).
        precios = np.array([p.precio for p in self.catalogo], dtype=float)
        rango = np.ptp(precios) if precios.size else 0.0
        precio_norm = (precios - precios.min()) / rango if rango else np.zeros_like(precios)
        self.matriz = np.column_stack([self.matriz, peso_precio * precio_norm])

        normas = np.linalg.norm(self.matriz, axis=1, keepdims=True)
        normas[normas == 0] = 1.0
        unitaria = self.matriz / normas
        # Matriz de similitud coseno de todos contra todos: A . A^T
        self.similitud = unitaria @ unitaria.T
        self._pos = {p.id: i for i, p in enumerate(self.catalogo)}

    def parecidos(self, producto, n: int = 3) -> list:
        """[(Producto, similitud)] de los n mas parecidos (sin incluirlo)."""
        fila = self.similitud[self._pos[producto.id]].copy()
        fila[self._pos[producto.id]] = -1.0
        orden = np.argsort(fila)[::-1][:n]
        return [(self.catalogo[i], float(fila[i])) for i in orden]

    def entre(self, a, b) -> float:
        """Similitud coseno entre dos productos."""
        return float(self.similitud[self._pos[a.id], self._pos[b.id]])

    def submatriz(self, productos) -> np.ndarray:
        """Submatriz de similitud de un subconjunto de productos."""
        posiciones = [self._pos[p.id] for p in productos]
        return self.similitud[np.ix_(posiciones, posiciones)]

    def para_carrito(self, ids, n: int = 3) -> list:
        """Recomienda productos fuera del carrito: promedio de similitud
        contra los productos del carrito (media por columnas)."""
        posiciones = [self._pos[i] for i in ids if i in self._pos]
        if not posiciones:
            return []
        puntaje = self.similitud[posiciones].mean(axis=0)
        puntaje[posiciones] = -1.0
        orden = np.argsort(puntaje)[::-1][:n]
        return [(self.catalogo[i], float(puntaje[i])) for i in orden]
