"""Busqueda, filtrado y orden del catalogo (listas, lambdas y sorted)."""

import unicodedata

ORDENES = {
    "original": "Catálogo (original)",
    "precio_asc": "Precio: menor a mayor",
    "precio_desc": "Precio: mayor a menor",
    "descuento": "Mayor descuento",
    "nombre": "Nombre (A-Z)",
}

# Cada orden es (funcion clave, descendente?). sorted() es estable, asi
# que los empates conservan el orden original del catalogo.
_CLAVES = {
    "precio_asc": (lambda p: p.precio_final, False),
    "precio_desc": (lambda p: p.precio_final, True),
    "descuento": (lambda p: p.descuento, True),
    "nombre": (lambda p: p.nombre, False),
}


def normalizar(texto: str) -> str:
    """Minusculas, sin tildes y con '_' como espacio."""
    sin_tildes = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return sin_tildes.lower().replace("_", " ").strip()


def coincide(producto, texto: str) -> bool:
    consulta = normalizar(texto)
    if not consulta:
        return True
    pajar = normalizar(f"{producto.nombre} {producto.categoria} {producto.subtipo}")
    return all(palabra in pajar for palabra in consulta.split())


def filtrar_catalogo(catalogo, texto="", categorias=None, rango=None,
                     solo_stock=False, orden="original") -> list:
    resultado = [
        p for p in catalogo
        if coincide(p, texto)
        and (categorias is None or p.categoria in categorias)
        and (rango is None or rango[0] <= p.precio_final <= rango[1])
        and (p.stock > 0 or not solo_stock)
    ]
    if orden in _CLAVES:
        clave, descendente = _CLAVES[orden]
        resultado = sorted(resultado, key=clave, reverse=descendente)
    return resultado


def aviso_stock(producto, umbral: int = 2) -> str:
    """'agotado', 'poco' (quedan <= umbral) o 'ok'."""
    if producto.stock <= 0:
        return "agotado"
    return "poco" if producto.stock <= umbral else "ok"
