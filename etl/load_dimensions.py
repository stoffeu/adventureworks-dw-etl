"""
TRANSFORM + LOAD das dimensões (staging -> dw), SCD Tipo 1.

Carga incremental: cada dimensão guarda em source_modified_date o maior
ModifiedDate entre as tabelas de staging que a compõem. Só são inseridas as
linhas cuja chave natural ainda não existe no DW, ou atualizadas as linhas
cuja data de modificação na origem é mais recente que a gravada no DW.
"""
import logging

from etl.db_connections import get_postgres_connection, log_load

log = logging.getLogger(__name__)


DIMENSION_SQL = {
    # ------------------------------------------------------------------ produto
    "dim_product": """
        WITH src AS (
            SELECT
                p.product_id,
                p.product_name,
                p.product_number,
                p.color,
                p.size,
                pc.name  AS category_name,
                psc.name AS subcategory_name,
                p.list_price,
                GREATEST(p.modified_date, psc.modified_date, pc.modified_date) AS source_modified_date
            FROM staging.stg_product p
            LEFT JOIN staging.stg_product_subcategory psc
                   ON p.product_subcategory_id = psc.product_subcategory_id
            LEFT JOIN staging.stg_product_category pc
                   ON psc.product_category_id = pc.product_category_id
        )
        INSERT INTO dw.dim_product (
            product_id, product_name, product_number, color, size,
            category_name, subcategory_name, list_price,
            source_modified_date, dw_load_date
        )
        SELECT s.product_id, s.product_name, s.product_number, s.color, s.size,
               s.category_name, s.subcategory_name, s.list_price,
               s.source_modified_date, now()
        FROM src s
        LEFT JOIN dw.dim_product d ON d.product_id = s.product_id
        WHERE d.product_key IS NULL
           OR s.source_modified_date > d.source_modified_date
        ON CONFLICT (product_id) DO UPDATE SET
            product_name         = EXCLUDED.product_name,
            product_number       = EXCLUDED.product_number,
            color                = EXCLUDED.color,
            size                 = EXCLUDED.size,
            category_name        = EXCLUDED.category_name,
            subcategory_name     = EXCLUDED.subcategory_name,
            list_price           = EXCLUDED.list_price,
            source_modified_date = EXCLUDED.source_modified_date,
            dw_load_date         = now();
    """,

    # ------------------------------------------------------------------ cliente
    "dim_customer": """
        WITH primary_address AS (
            SELECT DISTINCT ON (business_entity_id)
                   business_entity_id, address_id, modified_date
            FROM staging.stg_business_entity_address
            ORDER BY business_entity_id, address_id
        ),
        src AS (
            SELECT
                c.customer_id,
                NULLIF(TRIM(CONCAT(per.first_name, ' ', per.last_name)), '') AS person_name,
                st.name  AS store_name,
                c.account_number,
                addr.city,
                sp.name  AS state_province,
                cr.name  AS country_region,
                GREATEST(c.modified_date, per.modified_date, st.modified_date,
                         pa.modified_date, addr.modified_date, sp.modified_date,
                         cr.modified_date) AS source_modified_date
            FROM staging.stg_customer c
            LEFT JOIN staging.stg_person per ON c.person_id = per.business_entity_id
            LEFT JOIN staging.stg_store  st  ON c.store_id  = st.business_entity_id
            LEFT JOIN primary_address pa
                   ON pa.business_entity_id = COALESCE(c.person_id, c.store_id)
            LEFT JOIN staging.stg_address addr        ON pa.address_id = addr.address_id
            LEFT JOIN staging.stg_state_province sp   ON addr.state_province_id = sp.state_province_id
            LEFT JOIN staging.stg_country_region cr   ON sp.country_region_code = cr.country_region_code
        )
        INSERT INTO dw.dim_customer (
            customer_id, person_name, store_name, account_number,
            city, state_province, country_region,
            source_modified_date, dw_load_date
        )
        SELECT s.customer_id, s.person_name, s.store_name, s.account_number,
               s.city, s.state_province, s.country_region,
               s.source_modified_date, now()
        FROM src s
        LEFT JOIN dw.dim_customer d ON d.customer_id = s.customer_id
        WHERE d.customer_key IS NULL
           OR s.source_modified_date > d.source_modified_date
        ON CONFLICT (customer_id) DO UPDATE SET
            person_name          = EXCLUDED.person_name,
            store_name           = EXCLUDED.store_name,
            account_number       = EXCLUDED.account_number,
            city                 = EXCLUDED.city,
            state_province       = EXCLUDED.state_province,
            country_region       = EXCLUDED.country_region,
            source_modified_date = EXCLUDED.source_modified_date,
            dw_load_date         = now();
    """,

    # --------------------------------------------------------------- território
    "dim_sales_territory": """
        INSERT INTO dw.dim_sales_territory (
            territory_id, territory_name, country_region_code, territory_group,
            source_modified_date, dw_load_date
        )
        SELECT s.territory_id, s.name, s.country_region_code, s.territory_group,
               s.modified_date, now()
        FROM staging.stg_sales_territory s
        LEFT JOIN dw.dim_sales_territory d ON d.territory_id = s.territory_id
        WHERE d.territory_key IS NULL
           OR s.modified_date > d.source_modified_date
        ON CONFLICT (territory_id) DO UPDATE SET
            territory_name       = EXCLUDED.territory_name,
            country_region_code  = EXCLUDED.country_region_code,
            territory_group      = EXCLUDED.territory_group,
            source_modified_date = EXCLUDED.source_modified_date,
            dw_load_date         = now();
    """,

    # ---------------------------------------------------------------- vendedor
    "dim_sales_person": """
        WITH src AS (
            SELECT
                sp.business_entity_id AS sales_person_id,
                TRIM(CONCAT(per.first_name, ' ', per.last_name)) AS full_name,
                sp.sales_quota,
                GREATEST(sp.modified_date, per.modified_date) AS source_modified_date
            FROM staging.stg_sales_person sp
            LEFT JOIN staging.stg_person per ON sp.business_entity_id = per.business_entity_id
        )
        INSERT INTO dw.dim_sales_person (
            sales_person_id, full_name, sales_quota, is_unknown_member,
            source_modified_date, dw_load_date
        )
        SELECT s.sales_person_id, s.full_name, s.sales_quota, FALSE,
               s.source_modified_date, now()
        FROM src s
        LEFT JOIN dw.dim_sales_person d ON d.sales_person_id = s.sales_person_id
        WHERE d.sales_person_key IS NULL
           OR s.source_modified_date > d.source_modified_date
        ON CONFLICT (sales_person_id) DO UPDATE SET
            full_name            = EXCLUDED.full_name,
            sales_quota          = EXCLUDED.sales_quota,
            source_modified_date = EXCLUDED.source_modified_date,
            dw_load_date         = now();
    """,

    # ---------------------------------------------------------------- promoção
    "dim_promotion": """
        INSERT INTO dw.dim_promotion (
            special_offer_id, description, discount_pct,
            promotion_type, promotion_category,
            source_modified_date, dw_load_date
        )
        SELECT s.special_offer_id, s.description, s.discount_pct, s.type, s.category,
               s.modified_date, now()
        FROM staging.stg_special_offer s
        LEFT JOIN dw.dim_promotion d ON d.special_offer_id = s.special_offer_id
        WHERE d.promotion_key IS NULL
           OR s.modified_date > d.source_modified_date
        ON CONFLICT (special_offer_id) DO UPDATE SET
            description          = EXCLUDED.description,
            discount_pct         = EXCLUDED.discount_pct,
            promotion_type       = EXCLUDED.promotion_type,
            promotion_category   = EXCLUDED.promotion_category,
            source_modified_date = EXCLUDED.source_modified_date,
            dw_load_date         = now();
    """,
}


def load_dimension(dimension: str, run_id: str = "manual") -> int:
    """Executa a carga incremental de UMA dimensão (uma task no Airflow)."""
    sql = DIMENSION_SQL[dimension]
    pg_conn = get_postgres_connection()
    try:
        with pg_conn.cursor() as cur:
            cur.execute(sql)
            affected = cur.rowcount
        log_load(pg_conn, run_id, f"load:{dimension}", f"dw.{dimension}", affected)
        pg_conn.commit()
        log.info("[%s] %d linha(s) inserida(s)/atualizada(s).", dimension, affected)
        return affected
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        pg_conn.close()
