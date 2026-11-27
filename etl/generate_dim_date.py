"""
Geração da dimensão de datas (dw.dim_date).

O intervalo é calculado dinamicamente a partir dos pedidos que estão no
staging (de 01/01 do ano do primeiro pedido até 31/12 do ano do último),
de modo que pedidos novos com datas futuras sempre encontrem sua date_key.
Datas já existentes são ignoradas (ON CONFLICT DO NOTHING) -> incremental.
"""
import logging
from datetime import date, timedelta

import psycopg2.extras

from etl.config import DIM_DATE_MIN_START
from etl.db_connections import get_postgres_connection, log_load

log = logging.getLogger(__name__)

DIAS_SEMANA_PT = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
                  "Sexta-feira", "Sábado", "Domingo"]
MESES_PT = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
            "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def generate_dates(start_date: date, end_date: date):
    rows = []
    current = start_date
    while current <= end_date:
        day_of_week_iso = current.isoweekday()
        rows.append((
            int(current.strftime("%Y%m%d")),
            current,
            current.day,
            DIAS_SEMANA_PT[day_of_week_iso - 1],
            day_of_week_iso,
            current.month,
            MESES_PT[current.month - 1],
            (current.month - 1) // 3 + 1,
            current.year,
            day_of_week_iso in (6, 7),
        ))
        current += timedelta(days=1)
    return rows


def get_date_range(pg_conn):
    with pg_conn.cursor() as cur:
        cur.execute("SELECT MIN(order_date)::date, MAX(order_date)::date "
                    "FROM staging.stg_sales_order_header")
        min_d, max_d = cur.fetchone()
    start = min(date.fromisoformat(DIM_DATE_MIN_START), min_d or date.today())
    start = date(start.year, 1, 1)
    end = date((max_d or date.today()).year, 12, 31)
    return start, end


def load_dim_date(run_id: str = "manual") -> int:
    pg_conn = get_postgres_connection()
    try:
        start_date, end_date = get_date_range(pg_conn)
        rows = generate_dates(start_date, end_date)
        with pg_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM dw.dim_date")
            before = cur.fetchone()[0]
            psycopg2.extras.execute_batch(cur, """
                INSERT INTO dw.dim_date (
                    date_key, full_date, day, day_name, day_of_week,
                    month, month_name, quarter, year, is_weekend
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (date_key) DO NOTHING
            """, rows, page_size=1000)
            cur.execute("SELECT COUNT(*) FROM dw.dim_date")
            inserted = cur.fetchone()[0] - before
        log_load(pg_conn, run_id, "load:dim_date", "dw.dim_date", inserted)
        pg_conn.commit()
        log.info("[dim_date] intervalo %s a %s -> %d data(s) nova(s).",
                 start_date, end_date, inserted)
        return inserted
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        pg_conn.close()
