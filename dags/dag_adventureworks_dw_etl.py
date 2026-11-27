"""
DAG principal — ETL incremental AdventureWorks (SQL Server) -> Data Warehouse (PostgreSQL).

Fluxo:
    inicio
      -> verificar_conexoes
      -> [extract_staging]   15 tasks paralelas, uma por tabela OLTP (watermark por ModifiedDate)
      -> [load_dimensions]   dim_date + 5 dimensões; cada uma depende apenas das extrações que usa
      -> load_fact_sales     lookup de chaves substitutas + upsert incremental
      -> data_quality_checks
      -> calculate_kpis      executa os 10 KPIs (sql_kpis/02_kpis_sql.sql)
      -> fim
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup

from etl.extract import EXTRACTIONS, extract_table
from etl.generate_dim_date import load_dim_date
from etl.kpis import calculate_kpis
from etl.load_dimensions import load_dimension
from etl.load_fact import load_fact_sales
from etl.quality import check_connections, run_quality_checks


def task_id_for(source_table: str) -> str:
    """Sales.SalesOrderHeader -> sales_salesorderheader"""
    return source_table.replace(".", "_").lower()


# Quais extrações cada dimensão precisa (dependências finas entre tasks)
DIMENSION_DEPENDENCIES = {
    "dim_date": ["Sales.SalesOrderHeader"],
    "dim_product": ["Production.Product", "Production.ProductSubcategory",
                    "Production.ProductCategory"],
    "dim_customer": ["Sales.Customer", "Person.Person", "Sales.Store", "Person.Address",
                     "Person.BusinessEntityAddress", "Person.StateProvince",
                     "Person.CountryRegion"],
    "dim_sales_territory": ["Sales.SalesTerritory"],
    "dim_sales_person": ["Sales.SalesPerson", "Person.Person"],
    "dim_promotion": ["Sales.SpecialOffer"],
}
FACT_EXTRACT_DEPENDENCIES = ["Sales.SalesOrderHeader", "Sales.SalesOrderDetail",
                             "Production.Product"]

default_args = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}

with DAG(
    dag_id="adventureworks_dw_etl_incremental",
    description="ETL incremental AdventureWorks OLTP -> DW Star Schema (PostgreSQL)",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["adventureworks", "data-warehouse", "etl-incremental"],
    doc_md=__doc__,
) as dag:

    inicio = EmptyOperator(task_id="inicio")
    fim = EmptyOperator(task_id="fim")

    verificar_conexoes = PythonOperator(
        task_id="verificar_conexoes",
        python_callable=check_connections,
    )

    # ------------------------------------------------------------- EXTRACT
    extract_tasks = {}
    with TaskGroup(group_id="extract_staging",
                   tooltip="Extração incremental OLTP -> staging") as extract_group:
        for extraction in EXTRACTIONS:
            source = extraction["source_table"]
            extract_tasks[source] = PythonOperator(
                task_id=f"extract_{task_id_for(source)}",
                python_callable=extract_table,
                op_kwargs={"source_table": source, "run_id": "{{ run_id }}"},
                doc_md=f"Extrai `{source}` -> `{extraction['staging_table']}` "
                       f"(somente ModifiedDate > watermark).",
            )

    # ------------------------------------------------- TRANSFORM + LOAD (dims)
    dim_tasks = {}
    with TaskGroup(group_id="load_dimensions",
                   tooltip="Transformação e carga das dimensões (SCD Tipo 1)") as dims_group:
        dim_tasks["dim_date"] = PythonOperator(
            task_id="load_dim_date",
            python_callable=load_dim_date,
            op_kwargs={"run_id": "{{ run_id }}"},
        )
        for dim in ("dim_product", "dim_customer", "dim_sales_territory",
                    "dim_sales_person", "dim_promotion"):
            dim_tasks[dim] = PythonOperator(
                task_id=f"load_{dim}",
                python_callable=load_dimension,
                op_kwargs={"dimension": dim, "run_id": "{{ run_id }}"},
            )

    # ------------------------------------------------- TRANSFORM + LOAD (fato)
    load_fact = PythonOperator(
        task_id="load_fact_sales",
        python_callable=load_fact_sales,
        op_kwargs={"run_id": "{{ run_id }}"},
    )

    quality = PythonOperator(
        task_id="data_quality_checks",
        python_callable=run_quality_checks,
    )

    kpis = PythonOperator(
        task_id="calculate_kpis",
        python_callable=calculate_kpis,
    )

    # ---------------------------------------------------------- DEPENDÊNCIAS
    inicio >> verificar_conexoes >> list(extract_tasks.values())

    for dim, sources in DIMENSION_DEPENDENCIES.items():
        for source in sources:
            extract_tasks[source] >> dim_tasks[dim]

    list(dim_tasks.values()) >> load_fact
    for source in FACT_EXTRACT_DEPENDENCIES:
        extract_tasks[source] >> load_fact

    load_fact >> quality >> kpis >> fim
