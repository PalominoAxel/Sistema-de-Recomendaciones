"""Carrito de compras como clase (POO).

Antes el carrito era un dict suelto ({id: cantidad}); ahora encapsula
sus reglas (stock) y se comporta como una coleccion de Python gracias
a los metodos especiales __len__, __iter__, __contains__ y __bool__.
"""

from estadisticas import total_vectorizado


class StockInsuficiente(Exception):
    pass


class Carrito:
    def __init__(self):
        self._items = {}  # {id_producto: cantidad}

    # --- metodos especiales -------------------------------------------
    def __len__(self) -> int:
        """Unidades totales en el carrito."""
        return sum(self._items.values())

    def __iter__(self):
        return iter(list(self._items.items()))

    def __contains__(self, id_producto) -> bool:
        return id_producto in self._items

    def __bool__(self) -> bool:
        return bool(self._items)

    def __repr__(self) -> str:
        return f"Carrito({self._items})"

    # --- operaciones ----------------------------------------------------
    def cantidad(self, id_producto: int) -> int:
        return self._items.get(id_producto, 0)

    def agregar(self, producto, cantidad: int = 1) -> int:
        nueva = self.cantidad(producto.id) + cantidad
        if nueva > producto.stock:
            raise StockInsuficiente(producto.nombre)
        self._items[producto.id] = nueva
        return nueva

    def fijar(self, id_producto: int, cantidad: int) -> None:
        if cantidad <= 0:
            self._items.pop(id_producto, None)
        else:
            self._items[id_producto] = cantidad

    def quitar(self, id_producto: int) -> None:
        self._items.pop(id_producto, None)

    def vaciar(self) -> None:
        self._items.clear()

    def como_dict(self) -> dict:
        """Formato que espera MotorScala.cotizar."""
        return dict(self._items)

    def total_local(self, por_id: dict) -> float:
        """Estimacion rapida con NumPy (producto punto); el total
        oficial sigue calculandolo Scala."""
        ids = list(self._items)
        return total_vectorizado([por_id[i].precio_final for i in ids],
                                 [self._items[i] for i in ids])
