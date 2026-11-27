"""
DAG de apoio — recria o Data Warehouse (schemas staging e dw) a partir do DDL.

Executada manualmente. Zera os watermarks, de modo que a próxima execução da
DAG principal faça novamente a carga inicial completa (full load).
"""
from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

from etl.setup_dw import recreate_data_warehouse

with DAG(
    dag_id="adventureworks_dw_reset",
    description="Recria o DW a partir de ddl/01_ddl_data_warehouse.sql",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    tags=["adventureworks", "data-warehouse", "manutencao"],
    doc_md=__doc__,
) as dag:

    PythonOperator(
        task_id="recriar_data_warehouse",
        python_callable=recreate_data_warehouse,
    )
