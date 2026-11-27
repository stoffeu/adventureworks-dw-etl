"""
Configurações centrais da ETL.

As credenciais NÃO ficam mais no código: elas são cadastradas como
Airflow Connections (definidas via variáveis de ambiente no
docker-compose.yml) e lidas em tempo de execução pelos hooks do Airflow.
"""
import os

# IDs das Airflow Connections (ver AIRFLOW_CONN_* no docker-compose.yml)
MSSQL_CONN_ID = os.getenv("ETL_MSSQL_CONN_ID", "adventureworks_mssql")
POSTGRES_CONN_ID = os.getenv("ETL_POSTGRES_CONN_ID", "dw_postgres")

# Driver ODBC instalado na imagem do Airflow (docker/airflow/Dockerfile)
ODBC_DRIVER = os.getenv("ETL_ODBC_DRIVER", "ODBC Driver 18 for SQL Server")

# Caminhos dentro dos containers do Airflow (montados via volumes)
AIRFLOW_HOME = os.getenv("AIRFLOW_HOME", "/opt/airflow")
DDL_FILE = os.path.join(AIRFLOW_HOME, "ddl", "01_ddl_data_warehouse.sql")
KPI_SQL_FILE = os.path.join(AIRFLOW_HOME, "sql_kpis", "02_kpis_sql.sql")
KPI_OUTPUT_DIR = os.path.join(AIRFLOW_HOME, "output", "kpis")

# Data inicial mínima da dim_date (o fim é calculado a partir dos pedidos)
DIM_DATE_MIN_START = "2010-01-01"
