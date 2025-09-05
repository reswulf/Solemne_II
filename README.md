# DataViz Chile — Estaciones de Metro (CKAN)

Aplicación **Streamlit** que consume la API **CKAN** de datos.gob.cl para explorar estaciones del **Metro de Santiago**.  
Incluye **búsqueda** y **filtro por comuna**, **KPIs**, **gráficos de barras** (tema oscuro) y **mapa interactivo** con **pydeck** y colores (aprox.) por **línea**.

## Características
- Fuente abierta: CKAN `datastore_search` (datos.gob.cl).
- Filtros: texto libre (`q`) y **COMUNA** (exacto).
- **KPIs:** estaciones, comunas y líneas visibles (según filtros).
- **Gráficos**: 
  - Top 10 comunas (si no hay comuna seleccionada) **o**
  - Estaciones por **línea** en la comuna seleccionada.
- **Mapa**: puntos por estación con tooltip y color por línea + leyenda dinámica.

## Requisitos
- Python **3.11+** (probado con 3.12/3.13)

## Instalación (local)
```bash
# 1) Crear y activar entorno
python -m venv .venv-1
# Windows PowerShell
.\.venv-1\Scripts\Activate.ps1
# macOS / Linux
source .venv-1/bin/activate

# 2) Instalar dependencias
pip install -r requirements.txt

# 3) Ejecutar
streamlit run app.py # La app abrirá en http://localhost:8501

Estructura del proyecto:
.
├─ app.py
├─ requirements.txt
├─ .env.example
├─ src/
│  ├─ api.py      # Cliente CKAN (requests)
│  └─ data.py     # Normalización a DataFrame
└─ .venv-1/       # entorno local (ignorado por git)


