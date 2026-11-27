"""
Verificações de qualidade de dados executadas após a carga da fato.
Se alguma verificação falhar, a task falha e o Airflow sinaliza o problema.
"""
import logging

from etl.db_connections import get_postgres_connection, get_sqlserver_connection

log = logging.getLogger(__name__)


def check_connections():
    """Garante que origem (SQL Server) e destino (PostgreSQL) estão acessíveis."""
    sql_conn = get_sqlserver_connection()
    try:
        cur = sql_conn.cursor()
        cur.execute("SELECT DB_NAME(), COUNT(*) FROM Sales.SalesOrderHeader")
        db, orders = cur.fetchone()
        log.info("Origem OK: banco %s com %d pedidos.", db, orders)
    finally:
        sql_conn.close()

    pg_conn = get_postgres_connection()
    try:
        with pg_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM information_schema.tables "
                        "WHERE table_schema IN ('dw', 'staging')")
            n_tables = cur.fetchone()[0]
        if n_tables == 0:
            raise RuntimeError("Schemas dw/staging não encontrados. Execute a DAG "
                               "adventureworks_dw_reset ou recrie o container dw-postgres.")
        log.info("Destino OK: %d tabelas nos schemas dw/staging.", n_tables)
    finally:
        pg_conn.close()


CHECKS = [
    (
        "Todos os itens do staging foram carregados na fato",
        """
        SELECT COUNT(*)
        FROM staging.stg_sales_order_detail d
        LEFT JOIN dw.fact_sales f
               ON f.sales_order_id = d.sales_order_id
              AND f.sales_order_detail_id = d.sales_order_detail_id
        WHERE f.sales_key IS NULL
        """,
    ),
    (
        "Receita da fato confere com a receita do staging",
        """
        SELECT CASE WHEN ABS(
            COALESCE((SELECT SUM(line_total) FROM dw.fact_sales), 0) -
            COALESCE((SELECT SUM(line_total) FROM staging.stg_sales_order_detail), 0)
        ) < 0.01 THEN 0 ELSE 1 END
        """,
    ),
    (
        "Nenhuma linha da fato com métrica negativa",
        "SELECT COUNT(*) FROM dw.fact_sales WHERE order_qty <= 0 OR line_total < 0",
    ),
    (
        "Fato sem itens duplicados (chave natural)",
        """
        SELECT COUNT(*) FROM (
            SELECT sales_order_id, sales_order_detail_id
            FROM dw.fact_sales GROUP BY 1, 2 HAVING COUNT(*) > 1
        ) dup
        """,
    ),
]


def run_quality_checks() -> dict:
    pg_conn = get_postgres_connection()
    failures = []
    summary = {}
    try:
        with pg_conn.cursor() as cur:
            for name, sql in CHECKS:
                cur.execute(sql)
                bad = cur.fetchone()[0]
                status = "OK" if bad == 0 else f"FALHOU ({bad})"
                log.info("[qualidade] %s: %s", name, status)
                if bad:
                    failures.append(name)
            for table in ("dim_date", "dim_product", "dim_customer", "dim_sales_territory",
                          "dim_sales_person", "dim_promotion", "fact_sales"):
                cur.execute(f"SELECT COUNT(*) FROM dw.{table}")
                summary[table] = cur.fetchone()[0]
        log.info("[qualidade] volumetria do DW: %s", summary)
    finally:
        pg_conn.close()

    if failures:
        raise ValueError(f"Verificações de qualidade falharam: {failures}")
    return summary
