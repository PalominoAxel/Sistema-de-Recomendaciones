"""Interfaz web (Streamlit) del Motor de Recomendacion.

Python sigue siendo el orquestador: esta app solo es la capa visual
encima de los mismos puentes que usa main.py.
  - Scala  (scala_bridge.MotorScala.cotizar): catalogo, precios con
    descuento segun tipo de cliente y total del carrito.
  - Prolog (prolog_bridge.MotorPrologo): herencia, propiedades,
    accesorios recomendados y la red semantica completa.

Ejecutar desde la raiz del proyecto:
    python -m streamlit run python/app.py
"""

import time

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from carrito import Carrito, StockInsuficiente
from catalogo import ORDENES, aviso_stock, filtrar_catalogo
from comparar import cotizacion_a_csv, tabla_comparacion, totales_por_tipo
from estadisticas import mas_caros, promedio_por_categoria, resumen_precios
from historial import Historial
from modelos import CLIENTES_DISPONIBLES
from prolog_bridge import MotorPrologo
from scala_bridge import MotorScala
from similitud import MotorSimilitud

st.set_page_config(page_title="Motor de Recomendación", page_icon="🛍️", layout="wide")

ICONOS = {
    "laptop": "💻", "smartphone": "📱", "tablet": "📲", "television": "📺",
    "camisa": "👔", "pantalon": "👖", "chaqueta": "🧥", "zapatos": "👟",
    "silla": "🪑", "mesa": "🍽️", "lampara": "💡",
}
COLORES_CATEGORIA = {"electronica": "#3b82f6", "ropa": "#ec4899", "hogar": "#f59e0b"}

st.markdown(
    """
<style>
.tarjeta {border:1px solid rgba(128,128,128,.25); border-radius:14px; padding:14px 16px;
          margin-bottom:6px; background:rgba(128,128,128,.04);}
.tarjeta .icono {font-size:2.2rem; line-height:1;}
.tarjeta .nombre {font-weight:700; font-size:1.05rem; margin:6px 0 2px;}
.chip {display:inline-block; padding:2px 10px; border-radius:999px; font-size:.75rem;
       color:white; margin-right:4px;}
.precio {font-size:1.35rem; font-weight:800;}
.tachado {text-decoration:line-through; opacity:.55; font-size:.9rem; margin-left:6px;}
.dcto {color:#16a34a; font-weight:700; font-size:.85rem; margin-left:6px;}
.stock-ok {color:#16a34a; font-size:.8rem;}
.stock-no {color:#dc2626; font-size:.8rem; font-weight:700;}
.stock-poco {color:#d97706; font-size:.8rem; font-weight:700;}
.barra {height:5px; border-radius:4px; background:rgba(128,128,128,.25); margin-top:5px;}
.barra > div {height:100%; border-radius:4px;}
.cadena {font-size:1.05rem;}
.cadena b {padding:3px 10px; border-radius:8px; background:rgba(59,130,246,.15);}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- llamadas
# Cada llamada a Scala/Prolog es un subprocess (algunos segundos), asi
# que se cachean: misma entrada -> misma respuesta (funciones puras).

@st.cache_data(show_spinner=False)
def cotizar(tipo: str, nombre: str, items: tuple):
    inicio = time.perf_counter()
    cotizacion = MotorScala().cotizar(tipo, nombre, dict(items))
    return cotizacion, time.perf_counter() - inicio


@st.cache_resource(show_spinner=False)
def motor_prolog(hechos: tuple) -> MotorPrologo:
    motor = MotorPrologo()
    motor.construir_base_conocimiento(list(hechos))
    return motor


@st.cache_data(show_spinner=False)
def consultar(hechos: tuple, producto: str) -> dict:
    return motor_prolog(hechos).consultar_producto(producto)


@st.cache_data(show_spinner=False)
def red_semantica(hechos: tuple) -> dict:
    return motor_prolog(hechos).exportar_red()


def motor_similitud(hechos: tuple, tipo: str) -> MotorSimilitud:
    # Sin cache propio: construirlo cuesta milisegundos (21x21) y asi nunca
    # queda una instancia vieja si cambia la clase. Sus entradas si estan cacheadas.
    cot, _ = cotizar(tipo, "catalogo", ())
    return MotorSimilitud(cot.catalogo, red_semantica(hechos))


def bonito(atomo: str) -> str:
    return atomo.replace("_", " ").capitalize()


# ---------------------------------------------------------------- estado
estado = st.session_state
estado.setdefault("carrito", Carrito())
estado.setdefault("cotizacion_final", None)
estado.setdefault("clave_final", None)   # (tipo, nombre) para el que se calculo
estado.setdefault("deseos", set())       # accesorios elegidos (lista de deseos)


def vaciar_carrito():
    estado.carrito.vaciar()
    estado.cotizacion_final = None


def cambiar_cantidad(id_producto: int):
    estado.carrito.fijar(id_producto, estado[f"cant{id_producto}"])
    estado.cotizacion_final = None


def quitar_del_carrito(id_producto: int):
    estado.carrito.quitar(id_producto)
    estado.cotizacion_final = None


def alternar_deseo(accesorio: str):
    estado.deseos ^= {accesorio}  # diferencia simetrica: agrega o quita


def finalizar_compra(cotizacion, cliente_nombre: str, tipo: str):
    Historial().registrar(cliente_nombre, tipo, cotizacion, estado.deseos)
    vaciar_carrito()
    estado.deseos = set()
    st.toast("Compra registrada en el historial", icon="✅")

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("🛍️ Motor de Recomendación")
    st.caption("Python orquesta · Scala calcula · Prolog razona")

    nombre = st.text_input("Tu nombre", value=estado.get("nombre", ""), placeholder="Escribe tu nombre")
    estado.nombre = nombre
    clases = list(CLIENTES_DISPONIBLES.values())
    clase = st.radio(
        "Tipo de cliente", clases, format_func=lambda c: c.tipo.capitalize(), horizontal=True
    )
    cliente = clase(nombre.strip() or "Invitado")
    st.info(f"**{cliente.nombre}** · {cliente.beneficio()}")

try:
    with st.spinner("Ejecutando Módulo Scala (precios para tu tipo de cliente)..."):
        cotizacion, segundos_scala = cotizar(cliente.tipo, "catalogo", ())
    catalogo = cotizacion.catalogo
    por_id = {p.id: p for p in catalogo}
    hechos = tuple(cotizacion.hechos_prolog)
    with st.spinner("Preparando base de conocimiento Prolog..."):
        motor_prolog(hechos)
except (FileNotFoundError, RuntimeError, ValueError, OSError) as error:
    st.error("No se pudo ejecutar un motor externo. Verifica que `scala-cli` (Scala) y "
             "`swipl` (Prolog) estén instalados y que el proyecto esté completo.")
    st.code(str(error))
    st.stop()

with st.sidebar:
    st.divider()
    st.subheader("Buscar y filtrar")
    busqueda = st.text_input("Buscar", placeholder="Ej: laptop, ropa, silla...")
    orden = st.selectbox("Ordenar por", list(ORDENES), format_func=ORDENES.get)
    categorias = sorted({p.categoria for p in catalogo})
    elegidas = st.multiselect("Categorías", categorias, default=categorias, format_func=bonito)
    tope = max(p.precio for p in catalogo)
    rango = st.slider("Rango de precio final ($)", 0.0, float(tope), (0.0, float(tope)), step=10.0)
    solo_stock = st.toggle("Solo con stock", value=False)
    st.divider()
    unidades = len(estado.carrito)
    st.subheader(f"🛒 Carrito ({unidades})")
    if estado.carrito:
        for id_, cant in estado.carrito:
            st.markdown(f"{cant} × {por_id[id_].nombre_legible}")
        st.metric("Total estimado", f"${estado.carrito.total_local(por_id):,.2f}",
                  help="Estimación local con NumPy (producto punto). El total oficial lo calcula Scala.")
        st.button("🧹 Vaciar carrito", on_click=vaciar_carrito, width="stretch")
    else:
        st.caption("Vacío")
    if estado.deseos:
        st.caption(f"🧩 {len(estado.deseos)} accesorio(s) en tu lista de deseos")
    st.caption(f"Scala respondió en {segundos_scala:.1f}s · {len(catalogo)} productos · "
               f"{len(hechos)} hechos es_un/2 enviados a Prolog")


# ---------------------------------------------------------------- dialogos
@st.dialog("Recomendación del Módulo Prolog", width="large")
def ver_recomendacion(producto):
    with st.spinner("Consultando Prolog..."):
        datos = consultar(hechos, producto.nombre)
    st.markdown(f"### {ICONOS.get(producto.subtipo, '📦')} {producto.nombre_legible}")
    cadena = " → ".join(f"<b>{bonito(x)}</b>" for x in [producto.nombre, *datos["categorias"]])
    st.markdown("**Herencia (`es_un_transitivo/2`)**")
    st.markdown(f"<div class='cadena'>{cadena}</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Propiedades heredadas (`tiene_propiedad/2`)**")
        for prop in datos["propiedades"]:
            st.markdown(f"- {bonito(prop)}")
    with c2:
        st.markdown("**Accesorios recomendados (`recomendar_accesorio/2`)**")
        for acc in datos["accesorios"] or ["(ninguno)"]:
            st.markdown(f"- 🧩 {bonito(acc)}")
    st.graphviz_chart(grafo_producto(producto, datos), width="stretch")
    st.markdown("**Productos parecidos (similitud coseno con NumPy)**")
    for otro, puntaje in motor_similitud(hechos, cliente.tipo).parecidos(producto):
        st.markdown(f"- {ICONOS.get(otro.subtipo, '📦')} {otro.nombre_legible} · `{puntaje:.2f}`")


def grafo_producto(producto, datos) -> str:
    lineas = ['digraph{rankdir=LR; bgcolor="transparent";',
              'node[style="rounded,filled" shape=box fontname="Helvetica" fontsize=11];',
              'edge[color="#94a3b8" fontcolor="#94a3b8" fontsize=9];']
    camino = [producto.nombre, *datos["categorias"]]
    for nodo in camino:
        lineas.append(f'"{nodo}"[fillcolor="#bfdbfe"];')
    lineas[-len(camino)] = f'"{producto.nombre}"[fillcolor="#3b82f6" fontcolor="white"];'
    for a, b in zip(camino, camino[1:]):
        lineas.append(f'"{a}"->"{b}"[label="es_un" color="#3b82f6" penwidth=2];')
    for acc in datos["accesorios"]:
        lineas.append(f'"{acc}"[shape=note fillcolor="#fed7aa"];')
        lineas.append(f'"{producto.subtipo}"->"{acc}"[label="compatible" style=dashed];')
    lineas.append("}")
    return "\n".join(lineas)


def agregar(producto):
    try:
        estado.carrito.agregar(producto)
    except StockInsuficiente:
        st.toast(f"No hay más stock de {producto.nombre_legible}", icon="⚠️")
        return
    estado.cotizacion_final = None
    datos = consultar(hechos, producto.nombre)
    sugeridos = ", ".join(bonito(a) for a in datos["accesorios"][:3])
    st.toast(f"Agregado: {producto.nombre_legible}", icon="🛒")
    if sugeridos:
        st.toast(f"Prolog sugiere acompañarlo con: {sugeridos}", icon="🧠")


# ---------------------------------------------------------------- pestañas
(tab_catalogo, tab_comparar, tab_carrito, tab_historial,
 tab_red, tab_sim, tab_como) = st.tabs(
    ["🛍️ Catálogo", "⚖️ Comparar", f"🛒 Carrito ({unidades})", "🧾 Historial",
     "🕸️ Red semántica", "📐 Similitud", "⚙️ Cómo funciona"]
)

with tab_catalogo:
    visibles = filtrar_catalogo(catalogo, busqueda, elegidas, rango, solo_stock, orden)
    stock_maximo = max(p.stock for p in catalogo) or 1
    if not visibles:
        st.info("Ningún producto coincide con la búsqueda y los filtros.")
    st.caption(f"Mostrando {len(visibles)} de {len(catalogo)} productos · "
               f"precios calculados por Scala para cliente **{cliente.tipo}**")
    if visibles:
        r = resumen_precios(visibles, final=True)
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Mínimo", f"${r.minimo:,.2f}")
        s2.metric("Promedio", f"${r.promedio:,.2f}")
        s3.metric("Máximo", f"${r.maximo:,.2f}")
        s4.metric("Más caro", mas_caros(visibles, 1)[0].nombre_legible)
        with st.expander("Promedio por categoría (NumPy)"):
            st.bar_chart(promedio_por_categoria(visibles))
    columnas = st.columns(3)
    for indice, p in enumerate(visibles):
        with columnas[indice % 3]:
            color = COLORES_CATEGORIA.get(p.categoria, "#64748b")
            descuento = (f"<span class='tachado'>${p.precio:,.2f}</span>"
                         f"<span class='dcto'>-{p.descuento:.0%}</span>") if p.descuento else ""
            nivel = aviso_stock(p)
            stock = {
                "ok": f"<span class='stock-ok'>● {p.stock} en stock</span>",
                "poco": f"<span class='stock-poco'>● ¡Quedan solo {p.stock}!</span>",
                "agotado": "<span class='stock-no'>● Agotado</span>",
            }[nivel]
            color_barra = {"ok": "#16a34a", "poco": "#d97706", "agotado": "#dc2626"}[nivel]
            barra = (f"<div class='barra'><div style='width:{p.stock / stock_maximo:.0%};"
                     f"background:{color_barra}'></div></div>")
            st.markdown(
                f"""<div class='tarjeta'>
                <div class='icono'>{ICONOS.get(p.subtipo, '📦')}</div>
                <div class='nombre'>{p.nombre_legible}</div>
                <span class='chip' style='background:{color}'>{bonito(p.categoria)}</span>
                <span class='chip' style='background:#64748b'>{bonito(p.subtipo)}</span>
                <div style='margin-top:8px'><span class='precio'>${p.precio_final:,.2f}</span>{descuento}</div>
                {stock}{barra}</div>""",
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            if b1.button("🧠 Recomendar", key=f"rec{p.id}", width="stretch"):
                ver_recomendacion(p)
            b2.button("➕ Agregar", key=f"add{p.id}", width="stretch",
                      disabled=p.stock == 0, type="primary", on_click=agregar, args=(p,))

with tab_comparar:
    st.caption("Elige de 2 a 4 productos: precios y descuentos vienen de Scala; herencia, "
               "propiedades y accesorios de Prolog; la similitud de NumPy.")
    por_nombre = {p.nombre: p for p in catalogo}
    elegidos = st.multiselect("Productos a comparar", list(por_nombre), max_selections=4,
                              format_func=bonito)
    if len(elegidos) < 2:
        st.info("Selecciona al menos dos productos.")
    else:
        prods = [por_nombre[n] for n in elegidos]
        datos_prolog = {p.nombre: consultar(hechos, p.nombre) for p in prods}
        st.dataframe(pd.DataFrame(tabla_comparacion(prods, datos_prolog)).set_index("Característica"),
                     width="stretch")
        st.markdown("**Similitud coseno entre los productos elegidos (NumPy)**")
        etiquetas = [bonito(p.nombre) for p in prods]
        sub_matriz = motor_similitud(hechos, cliente.tipo).submatriz(prods)
        st.dataframe(pd.DataFrame(sub_matriz.round(2), index=etiquetas, columns=etiquetas),
                     width="stretch")

with tab_carrito:
    if not estado.carrito:
        st.info("Tu carrito está vacío. Agrega productos desde el catálogo.")
    else:
        for id_, cantidad in estado.carrito:
            p = por_id[id_]
            c1, c2, c3, c4 = st.columns([5, 2, 2, 1])
            c1.markdown(f"{ICONOS.get(p.subtipo, '📦')} **{p.nombre_legible}**  \n"
                        f"<small>${p.precio_final:,.2f} c/u</small>", unsafe_allow_html=True)
            # El widget conserva su propio valor entre ejecuciones: se sincroniza con
            # el carrito antes de dibujarlo (si no, "Agregar" desde el catalogo
            # quedaria pisado por la cantidad vieja del widget).
            estado[f"cant{id_}"] = cantidad
            c2.number_input("Cantidad", 1, p.stock, key=f"cant{id_}",
                            label_visibility="collapsed",
                            on_change=cambiar_cantidad, args=(id_,))
            c3.markdown(f"**${p.precio_final * cantidad:,.2f}**")
            c4.button("🗑️", key=f"del{id_}", on_click=quitar_del_carrito, args=(id_,))

        st.divider()
        if st.button("💳 Calcular total con Scala", type="primary"):
            with st.spinner("Scala está calculando el carrito (map + sum + pattern matching)..."):
                estado.cotizacion_final, _ = cotizar(
                    cliente.tipo, cliente.nombre, tuple(sorted(estado.carrito.como_dict().items()))
                )
                estado.clave_final = (cliente.tipo, cliente.nombre)
        # Un total calculado para otro tipo de cliente u otro nombre ya no vale.
        final = estado.cotizacion_final if estado.clave_final == (cliente.tipo, cliente.nombre) else None
        if final:
            m1, m2, m3 = st.columns(3)
            m1.metric("Subtotal sin descuento", f"${final.subtotal:,.2f}")
            m2.metric("Ahorro", f"${final.ahorro:,.2f}",
                      f"{final.ahorro / final.subtotal:.1%}" if final.subtotal else None)
            m3.metric("TOTAL", f"${final.total:,.2f}")
            st.success(f"Total calculado por `calcularTotalCarrito` (Scala) para "
                       f"{cliente.nombre} (cliente {cliente.tipo}).")
        else:
            st.caption("El total oficial lo calcula Scala; presiona el botón para obtenerlo.")

        if final:
            b_csv, b_fin = st.columns(2)
            b_csv.download_button(
                "⬇️ Descargar cotización (CSV)",
                cotizacion_a_csv(final, cliente.nombre, cliente.tipo, estado.deseos),
                file_name="cotizacion.csv", mime="text/csv", width="stretch")
            b_fin.button("✅ Finalizar compra", type="primary", width="stretch",
                         on_click=finalizar_compra, args=(final, cliente.nombre, cliente.tipo))

        clave_carrito = tuple(sorted(estado.carrito.como_dict().items()))
        st.subheader("🔀 ¿Cuánto pagaría con cada tipo de cliente?")
        if st.button("Comparar tipos de cliente (3 llamadas a Scala)"):
            with st.spinner("Scala está cotizando para regular, premium y nuevo..."):
                resultados = totales_por_tipo(
                    lambda tipo: cotizar(tipo, cliente.nombre, clave_carrito)[0])
            estado.comparacion_tipos = (clave_carrito, resultados)
        comparacion = estado.get("comparacion_tipos")
        if comparacion and comparacion[0] == clave_carrito:
            tabla = pd.DataFrame(
                [{"Tipo": tipo.capitalize(), "Subtotal": s, "Total": t, "Ahorro": ah}
                 for tipo, (s, t, ah) in comparacion[1].items()]
            ).set_index("Tipo").round(2)
            c_tabla, c_graf = st.columns([2, 3])
            c_tabla.dataframe(tabla, width="stretch")
            c_graf.bar_chart(tabla[["Total", "Ahorro"]])

        st.subheader("🧠 Completa tu compra")
        sugerencias = {}
        for id_, _ in estado.carrito:
            for acc in consultar(hechos, por_id[id_].nombre)["accesorios"]:
                sugerencias.setdefault(acc, []).append(por_id[id_].nombre_legible)
        if sugerencias:
            cols = st.columns(3)
            for i, (acc, origen) in enumerate(sugerencias.items()):
                with cols[i % 3]:
                    st.markdown(f"🧩 **{bonito(acc)}**  \n<small>para {', '.join(origen)}</small>",
                                unsafe_allow_html=True)
                    st.button("✅ En tu lista (quitar)" if acc in estado.deseos else "➕ Agregar a mi lista",
                              key=f"deseo_{acc}", on_click=alternar_deseo, args=(acc,))
        if estado.deseos:
            st.caption("Tu lista de deseos (accesorios sin precio en el catálogo): "
                       + ", ".join(bonito(a) for a in sorted(estado.deseos)))

        similares = motor_similitud(hechos, cliente.tipo).para_carrito(
            [id_ for id_, _ in estado.carrito])
        if similares:
            st.subheader("📐 Productos parecidos a tu carrito")
            st.caption("Similitud coseno calculada con NumPy sobre la red semántica.")
            cols = st.columns(3)
            for i, (p, s) in enumerate(similares):
                cols[i % 3].markdown(f"{ICONOS.get(p.subtipo, '📦')} **{p.nombre_legible}**  \n"
                                     f"<small>similitud {s:.2f} · ${p.precio_final:,.2f}</small>",
                                     unsafe_allow_html=True)

with tab_historial:
    historial = Historial()
    compras = historial.cargar()
    if not compras:
        st.info("Aún no hay compras. Calcula el total de un carrito y pulsa «Finalizar compra».")
    else:
        r = historial.resumen()
        h1, h2, h3, h4 = st.columns(4)
        h1.metric("Compras", r["compras"])
        h2.metric("Total gastado", f"${r['gastado']:,.2f}")
        h3.metric("Total ahorrado", f"${r['ahorrado']:,.2f}")
        h4.metric("Promedio por compra", f"${r['promedio']:,.2f}")
        for compra in reversed(compras):
            with st.expander(f"{compra['fecha']} · {compra['cliente']} ({compra['tipo']}) · "
                             f"${compra['total']:,.2f}"):
                st.dataframe(pd.DataFrame(compra["lineas"]), width="stretch", hide_index=True)
                if compra.get("lista_deseos"):
                    st.caption("Lista de deseos: " + ", ".join(compra["lista_deseos"]))
        st.button("🗑️ Borrar historial", on_click=historial.limpiar)
        st.caption("Guardado en `python/historial.json`.")

with tab_sim:
    motor_sim = motor_similitud(hechos, cliente.tipo)
    n = len(motor_sim.catalogo)
    nombres = [bonito(p.nombre) for p in motor_sim.catalogo]
    st.caption(f"Matriz de características {motor_sim.matriz.shape[0]}×{motor_sim.matriz.shape[1]} "
               f"(herencia, propiedades, accesorios y precio) → similitud coseno {n}×{n} con "
               "`A @ Aᵀ`. Más oscuro = más parecidos.")
    largo = pd.DataFrame({
        "producto": np.repeat(nombres, n),
        "contra": nombres * n,
        "similitud": motor_sim.similitud.ravel(),
    })
    mapa = alt.Chart(largo).mark_rect().encode(
        x=alt.X("contra:N", sort=nombres, title=None),
        y=alt.Y("producto:N", sort=nombres, title=None),
        color=alt.Color("similitud:Q", scale=alt.Scale(scheme="blues", domain=[0, 1])),
        tooltip=["producto", "contra", alt.Tooltip("similitud:Q", format=".2f")],
    ).properties(height=560)
    st.altair_chart(mapa, width="stretch")

with tab_red:
    red = red_semantica(hechos)
    c1, c2, c3 = st.columns([2, 2, 3])
    categoria_red = c1.selectbox("Categoría", ["todas", *categorias], format_func=bonito)
    candidatos = [p for p in catalogo if categoria_red in ("todas", p.categoria)]
    destacado = c2.selectbox("Resaltar producto", ["(ninguno)", *[p.nombre for p in candidatos]],
                             format_func=lambda n: n if n == "(ninguno)" else bonito(n))
    with c3:
        ver_props = st.checkbox("Mostrar propiedades", value=True)
        ver_accs = st.checkbox("Mostrar accesorios compatibles", value=categoria_red != "todas")

    camino = set()
    if destacado != "(ninguno)":
        camino = {destacado, *consultar(hechos, destacado)["categorias"]}

    def dentro(nodo: str) -> bool:
        if categoria_red == "todas":
            return True
        return nodo in ("producto", categoria_red) or any(
            nodo in (p.nombre, p.subtipo) for p in candidatos)

    instancias = {p.nombre for p in catalogo}
    dot = ['digraph{rankdir=LR; bgcolor="transparent"; nodesep=0.15; ranksep=0.6;',
           'node[style="rounded,filled" shape=box fontname="Helvetica" fontsize=10 fillcolor="#e2e8f0"];',
           'edge[color="#94a3b8" arrowsize=0.6];']
    nodos = set()
    for hijo, padre in red["ES_UN"]:
        if dentro(hijo) and dentro(padre):
            nodos |= {hijo, padre}
            resaltar = hijo in camino and padre in camino
            dot.append(f'"{hijo}"->"{padre}"' + ('[color="#ef4444" penwidth=2.5];' if resaltar else ";"))
    for nodo in nodos:
        if nodo in camino:
            relleno = '"#ef4444" fontcolor="white"'
        elif nodo == "producto":
            relleno = '"#1e293b" fontcolor="white"'
        elif nodo in COLORES_CATEGORIA:
            relleno = f'"{COLORES_CATEGORIA[nodo]}" fontcolor="white"'
        elif nodo in instancias:
            relleno = '"#f1f5f9"'
        else:
            relleno = '"#cbd5e1"'
        dot.append(f'"{nodo}"[fillcolor={relleno}];')
    if ver_props:
        for origen, prop in red["PROPIEDAD"]:
            if origen in nodos:
                dot.append(f'"p_{prop}"[label="{prop}" shape=ellipse fillcolor="#bbf7d0"];')
                dot.append(f'"{origen}"->"p_{prop}"[style=dotted color="#16a34a"];')
    if ver_accs:
        for origen, acc in red["COMPATIBLE"]:
            if origen in nodos:
                dot.append(f'"a_{acc}"[label="{acc}" shape=note fillcolor="#fed7aa"];')
                dot.append(f'"{origen}"->"a_{acc}"[style=dashed color="#f97316"];')
    dot.append("}")
    st.graphviz_chart("\n".join(dot), width="stretch")
    st.caption("Flechas sólidas: `es_un/2` · punteadas verdes: `propiedad/2` · "
               "discontinuas naranjas: `compatible/2`. Todos los arcos vienen de Prolog (`exportar_red/0`).")

with tab_como:
    st.subheader("Arquitectura multiparadigma")
    st.graphviz_chart(
        """digraph{rankdir=LR; bgcolor="transparent";
        node[shape=box style="rounded,filled" fontname="Helvetica" fontsize=11];
        edge[fontname="Helvetica" fontsize=9 color="#94a3b8" fontcolor="#64748b"];
        u[label="👤 Usuario\\n(navegador)" fillcolor="#e2e8f0"];
        py[label="Python (POO)\\nOrquestador + Streamlit" fillcolor="#fde68a"];
        sc[label="Scala (Funcional)\\nfilter · map · pattern matching" fillcolor="#fecaca"];
        pl[label="Prolog (Lógico)\\nred semántica · inferencia" fillcolor="#bfdbfe"];
        u->py[label="clics"]; py->u[label="interfaz"];
        py->sc[label="cotizar tipo cliente carrito"]; sc->py[label="PRECIO / ITEM / TOTAL\\nhechos es_un/2"];
        py->pl[label="catalogo_generado.pl\\n+ consulta"]; pl->py[label="CATEGORIA / PROPIEDAD\\nACCESORIO"];
        }""",
        width="stretch",
    )
    st.markdown(
        "1. **Scala** recibe el tipo de cliente y el carrito, aplica descuentos con *pattern matching* "
        "y traduce el catálogo a hechos `es_un/2`.\n"
        "2. **Python** combina esos hechos con `red_semantica.pl` y genera `catalogo_generado.pl`.\n"
        "3. **Prolog** infiere herencia, propiedades y accesorios por resolución y unificación.\n"
        "4. **Python** une ambas respuestas y las muestra en esta interfaz."
    )
    with st.expander(f"Hechos Prolog generados por Scala ({len(hechos)})"):
        st.code("\n".join(hechos), language="prolog")
