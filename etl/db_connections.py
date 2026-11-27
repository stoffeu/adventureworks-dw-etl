"""
Conexões com a origem (SQL Server / AdventureWorks) e o destino
(PostgreSQL / Data Warehouse), obtidas a partir das Airflow Connections.
"""
import pyodbc
from airflow.hooks.base import BaseHook
from airflow.providers.postgres.hooks.postgres import PostgresHook

from etl.config import MSSQL_CONN_ID, POSTGRES_CONN_ID, ODBC_DRIVER


def get_sqlserver_connection():
    """Abre uma conexão pyodbc com o AdventureWorks (OLTP)."""
    conn = BaseHook.get_connection(MSSQL_CONN_ID)
    conn_str = (
        f"DRIVER={{{ODBC_DRIVER}}};"
        f"SERVER={conn.host},{conn.port or 1433};"
        f"DATABASE={conn.schema};"
        f"UID={conn.login};"
        f"PWD={{{conn.password}}};"
        "Encrypt=yes;TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)


def get_postgres_connection():
    """Abre uma conexão psycopg2 com o Data Warehouse (PostgreSQL)."""
    return PostgresHook(postgres_conn_id=POSTGRES_CONN_ID).get_conn()


def log_load(pg_conn, run_id: str, task_name: str, target_table: str, rows: int):
    """Registra no log de cargas quantas linhas cada etapa afetou."""
    with pg_conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO staging.etl_load_log (dag_run_id, task_name, target_table, rows_affected)
            VALUES (%s, %s, %s, %s)
            """,
            (run_id, task_name, target_table, rows),
        )
