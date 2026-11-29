"""Datos de prueba compartidos: un catalogo y una red semantica pequenos,
para probar sin ejecutar Scala ni Prolog (pruebas rapidas y offline)."""

from modelos import Producto


def catalogo_prueba():
    return [
        Producto(1, "laptop_hp", "electronica", "laptop", 1200.0, 5),
        Producto(2, "laptop_dell", "electronica", "laptop", 1200.0, 3),
        Producto(3, "tv_lg", "electronica", "television", 800.0, 0),
        Producto(4, "camisa_polo", "ropa", "camisa", 40.0, 10),
        Producto(5, "silla_oficina", "hogar", "silla", 100.0, 2),
    ]


def red_prueba():
    return {
        "ES_UN": [
            ("laptop_hp", "laptop"), ("laptop_dell", "laptop"),
            ("tv_lg", "television"), ("camisa_polo", "camisa"),
            ("silla_oficina", "silla"),
            ("laptop", "electronica"), ("television", "electronica"),
            ("camisa", "ropa"), ("silla", "hogar"),
            ("electronica", "producto"), ("ropa", "producto"), ("hogar", "producto"),
        ],
        "PROPIEDAD": [
            ("producto", "tiene_precio"), ("electronica", "requiere_electricidad"),
            ("laptop", "portatil"), ("ropa", "textil"), ("hogar", "mobiliario"),
        ],
        "COMPATIBLE": [
            ("laptop", "mouse"), ("television", "soporte_pared"),
            ("camisa", "corbata"), ("silla", "cojin"),
        ],
    }
