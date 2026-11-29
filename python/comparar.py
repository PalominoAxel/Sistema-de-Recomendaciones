"""Comparaciones: productos entre si y tipos de cliente entre si."""

import csv
import io

TIPOS_CLIENTE = ("regular", "premium", "nuevo")


def totales_por_tipo(cotizar_fn, tipos=TIPOS_CLIENTE) -> dict:
    """{tipo: (subtotal, total, ahorro)} para un mismo carrito.

    `cotizar_fn(tipo)` debe devolver una Cotizacion (en la app llama a
    Scala); asi la funcion se puede probar sin ejecutar Scala.
    """
    resultado = {}
    for tipo in tipos:
        cot = cotizar_fn(tipo)
        resultado[tipo] = (cot.subtotal, cot.total, cot.ahorro)
    return resultado


def tabla_comparacion(productos, datos_prolog: dict) -> list:
    """Filas {"Característica": ..., <producto>: ...} listas para mostrar.

    `datos_prolog` es {nombre_producto: dict de consultar_producto()}.
    """
    def fila(titulo, extraer):
        return {"Característica": titulo, **{p.nombre: extraer(p) for p in productos}}

    return [
        fila("Categoría", lambda p: p.categoria),
        fila("Subtipo", lambda p: p.subtipo),
        fila("Precio", lambda p: f"${p.precio:,.2f}"),
        fila("Descuento", lambda p: f"{p.descuento:.0%}"),
        fila("Precio final", lambda p: f"${p.precio_final:,.2f}"),
        fila("Stock", lambda p: str(p.stock)),
        fila("Herencia", lambda p: " → ".join(datos_prolog[p.nombre]["categorias"])),
        fila("Propiedades", lambda p: ", ".join(datos_prolog[p.nombre]["propiedades"])),
        fila("Accesorios", lambda p: ", ".join(datos_prolog[p.nombre]["accesorios"]) or "-"),
    ]


def cotizacion_a_csv(cotizacion, cliente: str, tipo: str, deseos=()) -> str:
    """Texto CSV de una cotizacion (para st.download_button)."""
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["cliente", cliente, "tipo", tipo])
    escritor.writerow(["producto", "cantidad", "precio_unitario", "subtotal"])
    for linea in cotizacion.lineas:
        escritor.writerow([linea.producto.nombre, linea.cantidad,
                           f"{linea.precio_unitario:.2f}", f"{linea.subtotal:.2f}"])
    escritor.writerow(["subtotal_sin_descuento", f"{cotizacion.subtotal:.2f}"])
    escritor.writerow(["ahorro", f"{cotizacion.ahorro:.2f}"])
    escritor.writerow(["TOTAL", f"{cotizacion.total:.2f}"])
    if deseos:
        escritor.writerow(["lista_deseos_accesorios", *sorted(deseos)])
    return salida.getvalue()
