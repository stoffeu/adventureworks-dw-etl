"""
(Re)criação do Data Warehouse a partir do script DDL.
Usado pela DAG manual adventureworks_dw_reset para voltar ao estado inicial
e demonstrar a diferença entre a carga inicial (full) e as cargas incrementais.
"""
import logging

from etl.config import DDL_FILE
from etl.db_connections import get_postgres_connection

log = logging.getLogger(__name__)


def recreate_data_warehouse():
    with open(DDL_FILE, encoding="utf-8") as f:
        ddl = f.read()
    pg_conn = get_postgres_connection()
    try:
        with pg_conn.cursor() as cur:
            cur.execute(ddl)
        pg_conn.commit()
        log.info("Schemas staging e dw recriados a partir de %s.", DDL_FILE)
    finally:
        pg_conn.close()
