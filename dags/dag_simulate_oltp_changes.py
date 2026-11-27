"""
DAG de apoio — simula movimentação no OLTP para demonstrar a ETL incremental.

Executada manualmente. Insere pedidos novos e altera registros existentes no
AdventureWorks (sempre com ModifiedDate = GETDATE()) e, ao final, dispara a DAG
principal, que deve processar apenas essas linhas novas/modificadas.
"""
from datetime import datetime

from airflow import DAG
from airflow.models.param import Param
from airflow.operators.python import PythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator

from etl.simulate_changes import (insert_new_orders, update_customer_name,
                                  update_existing_order_line, update_product_price)

with DAG(
    dag_id="adventureworks_simulate_oltp_changes",
    description="Gera inserts/updates no AdventureWorks para testar a carga incremental",
    start_date=datetime(2025, 1, 1),
    schedule=None,
    catchup=False,
    render_template_as_native_obj=True,
    tags=["adventureworks", "simulacao", "etl-incremental"],
    params={
        "num_orders": Param(3, type="integer", minimum=1, maximum=50,
                            description="Quantidade de pedidos novos a criar"),
        "price_change_pct": Param(5.0, type="number",
                                  description="Reajuste (%) do preço de um produto"),
    },
    doc_md=__doc__,
) as dag:

    novos_pedidos = PythonOperator(
        task_id="inserir_novos_pedidos",
        python_callable=insert_new_orders,
        op_kwargs={"num_orders": "{{ params.num_orders }}"},
    )

    alterar_item = PythonOperator(
        task_id="alterar_item_pedido_existente",
        python_callable=update_existing_order_line,
    )

    alterar_preco = PythonOperator(
        task_id="reajustar_preco_produto",
        python_callable=update_product_price,
        op_kwargs={"pct": "{{ params.price_change_pct }}"},
    )

    alterar_cliente = PythonOperator(
        task_id="alterar_nome_cliente",
        python_callable=update_customer_name,
    )

    disparar_etl = TriggerDagRunOperator(
        task_id="disparar_etl_incremental",
        trigger_dag_id="adventureworks_dw_etl_incremental",
        wait_for_completion=False,
    )

    [novos_pedidos, alterar_item, alterar_preco, alterar_cliente] >> disparar_etl
