import os
import streamlit as st
import matplotlib.pyplot as plt
import pydeck as pdk
import pandas as pd
from dotenv import load_dotenv, find_dotenv
from src.api import fetch_datastore
from src.data import normalize_records

# ---- Setup ----
load_dotenv(find_dotenv(), override=True)
st.set_page_config(page_title="DataViz Chile (CKAN)", layout="wide")
st.title("Análisis de datos públicos — datos.gob.cl")
st.caption("Fuente: https://datos.gob.cl")

resource_id = os.getenv("CKAN_RESOURCE_ID", "")
if not resource_id:
    st.error("Falta configurar CKAN_RESOURCE_ID en tu .env"); st.stop()

# ---- Estilos / Constantes ----
ACCENT = "#007AFF"     # color acento (azul)
DARK_BG = "#0E1117"    # fondo dark
AXES   = "#E5E7EB"     # texto ejes
GRID   = "#334155"     # grilla
LINE_COLORS = {        # colores aprox. por línea
    "L1":[218,41,28,200],
    "L2":[255,205,0,200],
    "L3":[121,85,72,200],
    "L4":[0,114,206,200],
    "L4A":[126,194,243,200],
    "L5":[0,150,57,200],
    "L6":[125,65,132,200],
}

def render_bar(resumen, xlabel, title):
    """Barras con tema oscuro y color acento."""
    fig, ax = plt.subplots()
    ax.bar(resumen.index.astype(str), resumen.values, color=ACCENT)
    ax.set_xlabel(xlabel, color=AXES); ax.set_ylabel("N° de estaciones", color=AXES)
    ax.set_title(title, color=AXES); ax.tick_params(colors=AXES)
    for s in ax.spines.values(): s.set_color(GRID)
    ax.set_facecolor(DARK_BG); fig.patch.set_facecolor(DARK_BG)
    ax.grid(True, axis="y", color=GRID, alpha=0.4, linestyle="--", linewidth=0.6)
    plt.xticks(rotation=45, ha="right"); plt.tight_layout()
    st.pyplot(fig)

def prep_map_df(df: pd.DataFrame) -> pd.DataFrame:
    """Prepara df para pydeck: coords numéricas, alias y color por línea."""
    if df.empty or not {"LATITUD","LONGITUD"}.issubset(df.columns): return pd.DataFrame()
    m = df.rename(columns={"NOMBRE FANTASIA":"NOMBRE_FANTASIA"}).copy()
    # normaliza decimales y filtra nulos
    m["LATITUD"]  = pd.to_numeric(m["LATITUD"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    m["LONGITUD"] = pd.to_numeric(m["LONGITUD"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    m = m.dropna(subset=["LATITUD","LONGITUD"])
    # color por línea (fallback azul)
    if "CODIGO" in m.columns:
        m["COLOR"] = m["CODIGO"].astype(str).str.upper().apply(lambda c: LINE_COLORS.get(c, [0,122,255,180]))
    else:
        m["COLOR"] = [[0,122,255,180]] * len(m)
    return m

# ---- Sidebar ----
with st.sidebar:
    st.header("Parámetros")
    q = st.text_input("Buscar (q)", placeholder="Ej: LA FLORIDA, METRO, L4...")
    limit = st.number_input("Límite", 1, 5000, 500, 100)

# ---- Consulta base (para poblar comunas) ----
base_result = fetch_datastore(resource_id=resource_id, limit=limit, q=q or None)
base_df = normalize_records(base_result)
comunas = sorted(base_df["COMUNA"].dropna().unique().tolist()) if "COMUNA" in base_df.columns else []
with st.sidebar:
    comuna_sel = st.selectbox("Comuna", ["Todas"] + comunas if comunas else ["Todas"])

# ---- Consulta final (aplica filtro de comuna si corresponde) ----
result = (fetch_datastore(resource_id=resource_id, limit=limit, q=q or None,
                          filters={"COMUNA": comuna_sel})
          if comuna_sel != "Todas" else base_result)
df = normalize_records(result)

# ---- KPIs (según filtros actuales) ----
k_est = len(df)
k_com = df["COMUNA"].nunique() if "COMUNA" in df.columns else 0
k_lin = df["CODIGO"].nunique() if "CODIGO" in df.columns else 0
c1, c2, c3 = st.columns(3)
c1.metric("Estaciones (vista)", k_est)
c2.metric("Comunas (vista)", k_com)
c3.metric("Líneas (vista)", k_lin)

# ---- Tabla ----
st.subheader(f"Vista de datos (primeras {min(limit, len(df))} filas)")
st.dataframe(df, width="stretch")

# ---- Gráfico dinámico ----
titulo = "Gráfico: Estaciones por comuna (Top 10)" if comuna_sel == "Todas" \
         else f"Gráfico: Estaciones por línea en {comuna_sel}"
st.subheader(titulo)

if not df.empty:
    if comuna_sel != "Todas" and "CODIGO" in df.columns:
        resumen, xlabel = df["CODIGO"].value_counts().sort_index(), "Línea (CODIGO)"
        contexto = "línea"
    elif "COMUNA" in df.columns:
        resumen, xlabel = df["COMUNA"].value_counts().sort_values(ascending=False).head(10), "Comuna"
        contexto = "comuna"
    else:
        resumen = None

    if resumen is not None and not resumen.empty:
        render_bar(resumen, xlabel, "Distribución según filtros")
        # --- Reseña breve bajo el gráfico ---
        top_item = str(resumen.idxmax())
        top_val  = int(resumen.max())
        total    = int(resumen.sum())
        pct      = round(top_val / total * 100, 1) if total else 0.0
        if contexto == "comuna":
            st.caption(f"La **comuna** con más estaciones es **{top_item}** ({top_val}, {pct}%).")
        else:
            st.caption(f"En **{comuna_sel}**, la **línea** con más estaciones es **{top_item}** ({top_val}, {pct}%).")
    else:
        st.info("No hay datos para graficar con los filtros actuales.")
else:
    st.info("No hay datos para graficar.")

# ---- Mapa (pydeck con tooltip + color por línea) ----
st.subheader("Mapa de estaciones (según filtros)")
df_map = prep_map_df(df)
if not df_map.empty:
    lat_center, lon_center = float(df_map["LATITUD"].mean()), float(df_map["LONGITUD"].mean())
    layer = pdk.Layer("ScatterplotLayer", data=df_map,
                      get_position=["LONGITUD","LATITUD"], get_radius=70,
                      get_fill_color="COLOR", pickable=True)
    view = pdk.ViewState(latitude=lat_center, longitude=lon_center, zoom=10)
    tooltip = {"text":"Estación: {NOMBRE_FANTASIA}\nComuna: {COMUNA}\nLínea: {CODIGO}"} \
              if "NOMBRE_FANTASIA" in df_map.columns else {"text":"Comuna: {COMUNA}\nLínea: {CODIGO}"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view, tooltip=tooltip))

    # Reseña breve bajo el mapa
    n_est = len(df_map)
    n_com = df_map["COMUNA"].nunique() if "COMUNA" in df_map.columns else 0
    n_lin = df_map["CODIGO"].nunique() if "CODIGO" in df_map.columns else 0
    st.caption(f"Se visualizan **{n_est}** estaciones en **{n_com}** comunas y **{n_lin}** líneas (según filtros).")

    # Leyenda (solo líneas presentes)
    presentes = sorted(df_map["CODIGO"].astype(str).str.upper().unique()) if "CODIGO" in df_map.columns else []
    legend_colors = {k:v for k,v in LINE_COLORS.items() if k in presentes}
    if legend_colors:
        st.markdown("**Leyenda de líneas**")
        cols = st.columns(min(4, len(legend_colors)))
        for i, (linea, rgba) in enumerate(legend_colors.items()):
            r,g,b,_ = rgba
            swatch = f"<span style='display:inline-block;width:12px;height:12px;border-radius:50%;background: rgb({r},{g},{b}); margin-right:8px;'></span>"
            cols[i % len(cols)].markdown(swatch + linea, unsafe_allow_html=True)
else:
    st.info("No hay columnas LATITUD/LONGITUD para el mapa.")

# ---- Total reportado por CKAN ----
st.info(f"Total de filas en el recurso: {result.get('total', 'desconocido')}")
