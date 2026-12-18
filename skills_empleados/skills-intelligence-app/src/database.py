"""Database Layer, SQL execution with TTL cache.

Encapsulates all Databricks SDK interactions for SQL.
Thread-safe singleton pattern for the WorkspaceClient.
"""
import threading
import time
import traceback
import pandas as pd
from src.config import WAREHOUSE_ID, CACHE_TTL


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CLIENT SINGLETON
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_client = None
_client_lock = threading.Lock()


def get_client():
    """Lazy-init WorkspaceClient singleton (thread-safe)."""
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                from databricks.sdk import WorkspaceClient
                _client = WorkspaceClient()
    return _client


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SQL EXECUTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
_cache: dict[str, tuple[float, pd.DataFrame]] = {}
_cache_lock = threading.Lock()


def run_sql(query: str, use_cache: bool = True) -> pd.DataFrame:
    """Execute SQL via Databricks SDK with TTL cache.

    Devuelve un DataFrame vacio si la query falla. Los fallos se registran con
    el SQL y el error completo: un DataFrame vacio en la UI ("Sin datos") casi
    siempre significa permisos del service principal sobre el catalogo o el
    warehouse, y sin este log el sintoma es indistinguible de "no hay datos".
    """
    cache_key = query.strip()
    now = time.time()
    if use_cache:
        with _cache_lock:
            hit = _cache.get(cache_key)
        if hit is not None:
            ts, df = hit
            if now - ts < CACHE_TTL:
                return df

    try:
        from databricks.sdk.service.sql import StatementState
        w = get_client()
        resp = w.statement_execution.execute_statement(
            warehouse_id=WAREHOUSE_ID, statement=query, wait_timeout="50s"
        )
        # StatementState es un Enum, no un str: hay que comparar con sus miembros.
        pending = (StatementState.PENDING, StatementState.RUNNING)
        terminal_ko = (StatementState.FAILED, StatementState.CANCELED, StatementState.CLOSED)
        if resp.status and resp.status.state in pending:
            stmt_id = resp.statement_id
            for _ in range(12):
                time.sleep(5)
                resp = w.statement_execution.get_statement(stmt_id)
                if resp.status.state == StatementState.SUCCEEDED:
                    break
                if resp.status.state in terminal_ko:
                    print(f"[SQL {resp.status.state}] {resp.status.error} | query: {cache_key[:200]}")
                    return pd.DataFrame()
        if resp.status and resp.status.state == StatementState.SUCCEEDED:
            cols = [c.name for c in resp.manifest.schema.columns]
            rows = resp.result.data_array if resp.result and resp.result.data_array else []
            df = pd.DataFrame(rows, columns=cols)
            if use_cache:
                stored_at = time.time()
                with _cache_lock:
                    # Purga las entradas caducadas: la busqueda de taxonomia genera
                    # una clave por termino, asi que sin esto el dict crece sin limite.
                    for k in [k for k, (ts, _) in _cache.items() if stored_at - ts >= CACHE_TTL]:
                        del _cache[k]
                    _cache[cache_key] = (stored_at, df)
            return df
        state = resp.status.state if resp.status else None
        err = resp.status.error if resp.status else None
        print(f"[SQL {state}] {err} | query: {cache_key[:200]}")
    except Exception as e:
        print(f"[SQL Error] {type(e).__name__}: {e} | query: {cache_key[:200]}")
        traceback.print_exc()
    return pd.DataFrame()


def get_scalar(query: str, default=", ") -> str:
    """Get single scalar value from SQL."""
    df = run_sql(query)
    if not df.empty:
        return str(df.iloc[0, 0])
    return default
