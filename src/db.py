from contextlib import contextmanager
from typing import Any
import relate
from src.config import RELATE_DB_PATH

@contextmanager
def get_connection(db_path: str = RELATE_DB_PATH, read_only: bool = False):
    conn = relate.connect(db_path, read_only=read_only) if read_only else relate.connect(db_path)
    try:
        yield conn
    finally:
        conn.close()
        
def run_query(
    cypher: str, 
    params: dict[str, Any] | None = None,
    db_path: str = RELATE_DB_PATH,
    read_only: bool = False
) -> list[dict[str, Any]]:
    with get_connection(db_path=db_path, read_only=read_only) as conn:
        cursor = conn.execute(cypher, params or {})
        return [dict(row) for row in cursor]
    
def execute_write(
    cypher: str,
    params: dict[str, Any] | None = None,
    db_path: str = RELATE_DB_PATH
) -> None:
    with get_connection(db_path=db_path, read_only=False) as conn:
        conn.execute(cypher, params or {})
        
