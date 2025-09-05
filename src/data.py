import pandas as pd

def normalize_records(result: dict) -> pd.DataFrame:
    """
    Convierte 'result.records' en DataFrame.
    - result: objeto devuelto por fetch_datastore (CKAN)
    """
    records = result.get("records", [])  # lista de filas (dict)
    return pd.DataFrame.from_records(records)
