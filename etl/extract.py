
"""
EXTRACT — extração incremental SQL Server (AdventureWorks) -> staging (PostgreSQL).

Cada tabela de origem possui um watermark (maior ModifiedDate já extraído)
guardado em staging.etl_control. A cada execução somente as linhas com
ModifiedDate > watermark são lidas da origem e gravadas no staging via upsert.
"""
import logging
from datetime import datetime

import psycopg2.extras

from etl.db_connections import get_sqlserver_connection, get_postgres_connection, log_load

log = logging.getLogger(__name__)

EXTRACTIONS = [
    {
        "source_table": "Sales.SalesOrderHeader",
        "staging_table": "staging.stg_sales_order_header",
        "pk_columns": ["sales_order_id"],
        "query": """
            SELECT SalesOrderID, OrderDate, CustomerID, SalesPersonID,
                   TerritoryID, OnlineOrderFlag, ModifiedDate
            FROM Sales.SalesOrderHeader
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["sales_order_id", "order_date", "customer_id",
                    "sales_person_id", "territory_id", "online_order_flag",
                    "modified_date"],
    },
    {
        "source_table": "Sales.SalesOrderDetail",
        "staging_table": "staging.stg_sales_order_detail",
        "pk_columns": ["sales_order_id", "sales_order_detail_id"],
        "query": """
            SELECT SalesOrderID, SalesOrderDetailID, ProductID, SpecialOfferID,
                   OrderQty, UnitPrice, UnitPriceDiscount, LineTotal, ModifiedDate
            FROM Sales.SalesOrderDetail
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["sales_order_id", "sales_order_detail_id", "product_id",
                    "special_offer_id", "order_qty", "unit_price",
                    "unit_price_discount", "line_total", "modified_date"],
    },
    {
        "source_table": "Production.Product",
        "staging_table": "staging.stg_product",
        "pk_columns": ["product_id"],
        "query": """
            SELECT ProductID, Name, ProductNumber, Color, Size,
                   StandardCost, ListPrice, ProductSubcategoryID, ModifiedDate
            FROM Production.Product
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["product_id", "product_name", "product_number", "color",
                    "size", "standard_cost", "list_price",
                    "product_subcategory_id", "modified_date"],
    },
    {
        "source_table": "Production.ProductSubcategory",
        "staging_table": "staging.stg_product_subcategory",
        "pk_columns": ["product_subcategory_id"],
        "query": """
            SELECT ProductSubcategoryID, ProductCategoryID, Name, ModifiedDate
            FROM Production.ProductSubcategory
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["product_subcategory_id", "product_category_id", "name",
                    "modified_date"],
    },
    {
        "source_table": "Production.ProductCategory",
        "staging_table": "staging.stg_product_category",
        "pk_columns": ["product_category_id"],
        "query": """
            SELECT ProductCategoryID, Name, ModifiedDate
            FROM Production.ProductCategory
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["product_category_id", "name", "modified_date"],
    },
    {
        "source_table": "Sales.Customer",
        "staging_table": "staging.stg_customer",
        "pk_columns": ["customer_id"],
        "query": """
            SELECT CustomerID, PersonID, StoreID, AccountNumber, ModifiedDate
            FROM Sales.Customer
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["customer_id", "person_id", "store_id", "account_number",
                    "modified_date"],
    },
    {
        "source_table": "Person.Person",
        "staging_table": "staging.stg_person",
        "pk_columns": ["business_entity_id"],
        "query": """
            SELECT BusinessEntityID, FirstName, LastName, ModifiedDate
            FROM Person.Person
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["business_entity_id", "first_name", "last_name",
                    "modified_date"],
    },
    {
        "source_table": "Sales.Store",
        "staging_table": "staging.stg_store",
        "pk_columns": ["business_entity_id"],
        "query": """
            SELECT BusinessEntityID, Name, ModifiedDate
            FROM Sales.Store
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["business_entity_id", "name", "modified_date"],
    },
    {
        "source_table": "Person.Address",
        "staging_table": "staging.stg_address",
        "pk_columns": ["address_id"],
        "query": """
            SELECT AddressID, City, StateProvinceID, ModifiedDate
            FROM Person.Address
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["address_id", "city", "state_province_id", "modified_date"],
    },
    {
        "source_table": "Person.BusinessEntityAddress",
        "staging_table": "staging.stg_business_entity_address",
        "pk_columns": ["business_entity_id", "address_id"],
        "query": """
            SELECT BusinessEntityID, AddressID, ModifiedDate
            FROM Person.BusinessEntityAddress
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["business_entity_id", "address_id", "modified_date"],
    },
    {
        "source_table": "Person.StateProvince",
        "staging_table": "staging.stg_state_province",
        "pk_columns": ["state_province_id"],
        "query": """
            SELECT StateProvinceID, Name, CountryRegionCode, ModifiedDate
            FROM Person.StateProvince
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["state_province_id", "name", "country_region_code",
                    "modified_date"],
    },
    {
        "source_table": "Person.CountryRegion",
        "staging_table": "staging.stg_country_region",
        "pk_columns": ["country_region_code"],
        "query": """
            SELECT CountryRegionCode, Name, ModifiedDate
            FROM Person.CountryRegion
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["country_region_code", "name", "modified_date"],
    },
    {
        "source_table": "Sales.SalesTerritory",
        "staging_table": "staging.stg_sales_territory",
        "pk_columns": ["territory_id"],
        "query": """
            SELECT TerritoryID, Name, CountryRegionCode, [Group], ModifiedDate
            FROM Sales.SalesTerritory
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["territory_id", "name", "country_region_code",
                    "territory_group", "modified_date"],
    },
    {
        "source_table": "Sales.SalesPerson",
        "staging_table": "staging.stg_sales_person",
        "pk_columns": ["business_entity_id"],
        "query": """
            SELECT BusinessEntityID, SalesQuota, ModifiedDate
            FROM Sales.SalesPerson
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["business_entity_id", "sales_quota", "modified_date"],
    },
    {
        "source_table": "Sales.SpecialOffer",
        "staging_table": "staging.stg_special_offer",
        "pk_columns": ["special_offer_id"],
        "query": """
            SELECT SpecialOfferID, Description, DiscountPct, [Type], Category,
                   ModifiedDate
            FROM Sales.SpecialOffer
            WHERE ModifiedDate > CAST(? AS DATETIME)
        """,
        "columns": ["special_offer_id", "description", "discount_pct",
                    "type", "category", "modified_date"],
    },
]


EXTRACTIONS_BY_TABLE = {e["source_table"]: e for e in EXTRACTIONS}


def get_watermark(pg_conn, source_table: str) -> datetime:
    """Lê o último ModifiedDate extraído desta tabela de origem."""
    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT last_extracted_timestamp FROM staging.etl_control "
            "WHERE source_table = %s",
            (source_table,),
        )
        row = cur.fetchone()
        return row[0] if row else datetime(1900, 1, 1)


def update_watermark(pg_conn, source_table: str, new_watermark: datetime, rows_processed: int):
    """Avança o watermark (mesma transação do upsert -> carga atômica)."""
    with pg_conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO staging.etl_control
                   (source_table, last_extracted_timestamp, last_run_datetime, rows_processed)
            VALUES (%s, %s, now(), %s)
            ON CONFLICT (source_table) DO UPDATE SET
                last_extracted_timestamp = EXCLUDED.last_extracted_timestamp,
                last_run_datetime        = EXCLUDED.last_run_datetime,
                rows_processed           = EXCLUDED.rows_processed
            """,
            (source_table, new_watermark, rows_processed),
        )


def touch_control(pg_conn, source_table: str):
    """Registra a execução mesmo quando não houve linhas novas."""
    with pg_conn.cursor() as cur:
        cur.execute(
            "UPDATE staging.etl_control SET last_run_datetime = now(), rows_processed = 0 "
            "WHERE source_table = %s",
            (source_table,),
        )


def upsert_staging_rows(pg_conn, staging_table: str, columns: list, pk_columns: list, rows: list):
    """INSERT ... ON CONFLICT DO UPDATE: insere novas linhas e atualiza as modificadas."""
    cols_sql = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))
    conflict_cols = ", ".join(pk_columns)
    update_cols = [c for c in columns if c not in pk_columns]
    update_sql = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_cols])

    sql = f"""
        INSERT INTO {staging_table} ({cols_sql})
        VALUES ({placeholders})
        ON CONFLICT ({conflict_cols})
        DO UPDATE SET {update_sql}
    """
    with pg_conn.cursor() as cur:
        psycopg2.extras.execute_batch(cur, sql, rows, page_size=1000)


def extract_table(source_table: str, run_id: str = "manual") -> int:
    """
    Extrai incrementalmente UMA tabela de origem para o staging.
    Cada tabela vira uma task independente no Airflow.
    Retorna o número de linhas novas/modificadas (vai para o XCom).
    """
    extraction = EXTRACTIONS_BY_TABLE[source_table]
    staging_table = extraction["staging_table"]
    columns = extraction["columns"]

    sql_conn = get_sqlserver_connection()
    pg_conn = get_postgres_connection()
    try:
        watermark = get_watermark(pg_conn, source_table)
        log.info("[%s] watermark atual: %s", source_table, watermark)

        cursor = sql_conn.cursor()
        cursor.execute(extraction["query"], watermark)
        rows = [tuple(row) for row in cursor.fetchall()]

        if not rows:
            touch_control(pg_conn, source_table)
            log_load(pg_conn, run_id, f"extract:{source_table}", staging_table, 0)
            pg_conn.commit()
            log.info("[%s] nenhuma linha nova/modificada desde o último watermark.", source_table)
            return 0

        new_watermark = max(row[columns.index("modified_date")] for row in rows)

        upsert_staging_rows(pg_conn, staging_table, columns, extraction["pk_columns"], rows)
        update_watermark(pg_conn, source_table, new_watermark, len(rows))
        log_load(pg_conn, run_id, f"extract:{source_table}", staging_table, len(rows))
        pg_conn.commit()

        log.info("[%s] %d linha(s) extraída(s) para %s. Novo watermark: %s",
                 source_table, len(rows), staging_table, new_watermark)
        return len(rows)
    except Exception:
        pg_conn.rollback()
        raise
    finally:
        sql_conn.close()
        pg_conn.close()
