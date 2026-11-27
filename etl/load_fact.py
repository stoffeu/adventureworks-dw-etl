"""
TRANSFORM + LOAD da tabela fato dw.fact_sales (staging -> dw).

Grão: uma linha de item de pedido (Sales.SalesOrderDetail).
Carga incremental: só entram itens que ainda não existem na fato ou cujo
ModifiedDate (do item ou do cabeçalho do pedido) é mais recente que o
source_modified_date já gravado. O lookup das chaves substitutas é feito
pelas chaves naturais nas dimensões.
"""
import logging

from etl.db_connections import get_postgres_connection, log_load

log = logging.getLogger(__name__)


FACT_SALES_SQL = """
    WITH src AS (
        SELECT
            CAST(TO_CHAR(h.order_date, 'YYYYMMDD') AS INT) AS date_key,
            dp.product_key,
            dc.customer_key,
            dt.territory_key,
            COALESCE(dsp.sales_person_key, -1) AS sales_person_key,
            dpr.promotion_key,
            d.sales_order_id,
            d.sales_order_detail_id,
            d.order_qty,
            d.unit_price,
            d.unit_price_discount,
            d.line_total,
            sp_prod.standard_cost,
            h.online_order_flag,
            GREATEST(d.modified_date, h.modified_date) AS source_modified_date
        FROM staging.stg_sales_order_detail d
        JOIN staging.stg_sales_order_header h ON d.sales_order_id = h.sales_order_id
        JOIN staging.stg_product sp_prod       ON d.product_id = sp_prod.product_id
        JOIN dw.dim_product dp                 ON d.product_id = dp.product_id
        JOIN dw.dim_customer dc                ON h.customer_id = dc.customer_id
        JOIN dw.dim_sales_territory dt         ON h.territory_id = dt.territory_id
        JOIN dw.dim_promotion dpr              ON d.special_offer_id = dpr.special_offer_id
        LEFT JOIN dw.dim_sales_person dsp      ON h.sales_person_id = dsp.sales_person_id
    )
    INSERT INTO dw.fact_sales (
        date_key, product_key, customer_key, territory_key,
        sales_person_key, promotion_key,
        sales_order_id, sales_order_detail_id,
        order_qty, unit_price, unit_price_discount, line_total,
        standard_cost, online_order_flag,
        source_modified_date, dw_load_date
    )
    SELECT s.date_key, s.product_key, s.customer_key, s.territory_key,
           s.sales_person_key, s.promotion_key,
           s.sales_order_id, s.sales_order_detail_id,
           s.order_qty, s.unit_price, s.unit_price_discount, s.line_total,
           s.standard_cost, s.online_order_flag,
           s.source_modified_date, now()
    FROM src s
    LEFT JOIN dw.fact_sales existing
           ON existing.sales_order_id = s.sales_order_id
          AND existing.sales_order_detail_id = s.sales_order_detail_id
    WHERE existing.sales_key IS NULL
       OR s.source_modified_date > existing.source_modified_date
    ON CONFLICT (sales_order_id, sales_order_detail_id) DO UPDATE SET
        date_key             = EXCLUDED.date_key,
        product_key          = EXCLUDED.product_key,
        customer_key         = EXCLUDED.customer_key,
        territory_key        = EXCLUDED.territory_key,
        sales_person_key     = EXCLUDED.sales_person_key,
        promotion_key        = EXCLUDED.promotion_key,
        order_qty            = EXCLUDED.order_qty,
        unit_price           = EXCLUDED.unit_price,
        unit_price_discount  = EXCLUDED.unit_price_discount,
        line_total           = EXCLUDED.line_total,
        standard_cost        = EXCLUDED.standard_cost,
        online_order_flag    = EXCLUDED.online_order_flag,
        source_modified_date = EXCLUDED.source_modified_date,
        dw_load_date         = now()
    RETURNING (xmax = 0) AS inserted;
"""


def load_fact_sales(run_id: str = "manual") -> dict:
    """Carga incremental da fato. Retorna quantas linhas foram inseridas/atualizadas."""
    pg_conn = get_postgres_connection()
    try:
        with pg_conn.cursor() as cur:
            cur.execute(FACT_SALES_SQL)
            results = cur.fetchall()
        inserted = sum(1 for (is_insert,) in results if is_insert)
        updated = len(results) - inserted
        log_load(pg_conn, run_id, "load:fact_sales", "dw.fact_sales", len(results))
        pg_conn.commit()
        log.info("[fact_sales] %d linha(s) inserida(s), %d atualizada(s).", inserted, updated)
        return {"inserted": inserted, "updated": updated}
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        pg_conn.close()
