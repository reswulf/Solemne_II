import os
import json
import requests
from dotenv import load_dotenv, find_dotenv

# Carga .env para tener URL y defaults disponibles
load_dotenv(find_dotenv(), override=True)

# Endpoint del DataStore (puede configurarse por .env)
DATASTORE_URL = os.getenv(
    "CKAN_DATASTORE_URL",
    "https://datos.gob.cl/es/api/3/action/datastore_search"
)

# Límite por defecto si no se pasa 'limit' en la llamada
DEFAULT_LIMIT = int(os.getenv("DEFAULT_LIMIT", "500"))

class CkanAPIError(RuntimeError):
    """Error de negocio o comunicación al consultar CKAN."""
    pass

def fetch_datastore(
    resource_id: str,
    limit: int | None = None,
    offset: int = 0,
    q: str | None = None,
    filters: dict | None = None,
) -> dict:
    """
    Llama a CKAN /datastore_search y retorna 'result' (records, fields, total).

    - resource_id: GUID del recurso (obligatorio)
    - limit: tamaño de página
    - offset: desplazamiento para paginar
    - q: término de búsqueda libre (se aplica a todas las columnas)
    - filters: filtro exacto por columna (dict), e.g. {"COMUNA": "PUENTE ALTO"}
    """
    if not resource_id:
        raise ValueError("resource_id vacío")

    # Normaliza 'q' (evita enviar solo espacios)
    if q is not None:
        q = q.strip() or None

    # Construye parámetros de consulta
    params: dict = {
        "resource_id": resource_id,
        "limit": limit or DEFAULT_LIMIT,
        "offset": offset,
    }
    if q:
        params["q"] = q
    if filters:
        # CKAN espera 'filters' como JSON
        params["filters"] = json.dumps(filters)

    try:
        # GET a CKAN con timeout de red
        resp = requests.get(DATASTORE_URL, params=params, timeout=30)
        resp.raise_for_status()  # errores HTTP
        payload = resp.json()    # puede levantar ValueError si no es JSON
    except requests.exceptions.RequestException as e:
        # Errores de red, DNS, timeouts, etc.
        raise CkanAPIError(f"Error de red al consultar CKAN: {e}") from e
    except ValueError as e:
        # Respuesta no JSON (o dañada)
        raise CkanAPIError("Respuesta de CKAN no es JSON válido.") from e

    if not payload.get("success"):
        # CKAN respondió pero con error de negocio
        raise CkanAPIError(f"CKAN devolvió success=False: {payload}")

    return payload["result"]  # contiene fields, records, total
