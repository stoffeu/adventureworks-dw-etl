# Data Warehouse AdventureWorks com ETL incremental no Apache Airflow

Data Warehouse em **Star Schema** (PostgreSQL) construído a partir do banco
transacional **AdventureWorks2016** (SQL Server). A ETL é **incremental**
e orquestrada pelo **Apache Airflow**. Todo o ambiente sobe com **Docker
Compose**, inclusive o AdventureWorks, que é restaurado automaticamente.

![DAG principal](docs/img/02b_dag_grupo_extract_staging.png)

---

## 1. Arquitetura

```
┌──────────────────────────┐     ┌────────────────────────────────────────────┐     ┌────────────────────────────┐
│  SQL Server 2022         │     │  Apache Airflow 2.10 (LocalExecutor)       │     │  PostgreSQL 16             │
│  AdventureWorks2016      │────▶│  DAG adventureworks_dw_etl_incremental     │────▶│  schema staging (cópia OLTP│
│  (OLTP / origem)         │     │  extract → dimensões → fato → qualidade    │     │   + controle de watermark) │
│  container: sqlserver    │     │  → KPIs                                    │     │  schema dw (Star Schema)   │
└──────────────────────────┘     └────────────────────────────────────────────┘     └────────────────────────────┘
        porta 1433                         http://localhost:8080                         porta 5439
```

| Serviço (docker compose) | Função | Porta no host |
|---|---|---|
| `sqlserver` | Origem OLTP. O AdventureWorks2016 é restaurado na 1ª subida | 1433 |
| `dw-postgres` | Data Warehouse. `ddl/01_ddl_data_warehouse.sql` roda na 1ª subida | 5439 |
| `airflow-webserver` | Interface web do Airflow | 8080 |
| `airflow-scheduler` | Agenda e executa as tasks | — |
| `airflow-db` | Banco de metadados do Airflow | — |
| `airflow-init` | Migra o banco do Airflow e cria o usuário admin (roda uma vez) | — |

## 2. Estrutura do repositório

```
├── docker-compose.yml              # ambiente completo
├── .env.example                    # variáveis opcionais (senhas, UID)
├── docker/
│   ├── airflow/Dockerfile          # Airflow + driver ODBC 18 do SQL Server + pyodbc
│   └── sqlserver/                  # SQL Server + download/restauração do AdventureWorks2016
├── dags/
│   ├── dag_adventureworks_dw_etl.py      # DAG principal: ETL incremental
│   ├── dag_simulate_oltp_changes.py      # DAG de apoio: gera inserts/updates no OLTP
│   └── dag_reset_dw.py                   # DAG de apoio: recria o DW (volta à carga full)
├── etl/                            # código Python chamado pelas tasks
│   ├── config.py                   # IDs das Airflow Connections e caminhos
│   ├── db_connections.py           # conexões via hooks do Airflow + log de cargas
│   ├── extract.py                  # extração incremental por watermark (15 tabelas)
│   ├── generate_dim_date.py        # dimensão de datas (intervalo dinâmico)
│   ├── load_dimensions.py          # carga incremental das dimensões (SCD Tipo 1)
│   ├── load_fact.py                # carga incremental da fato
│   ├── quality.py                  # verificação de conexões e de qualidade de dados
│   ├── kpis.py                     # executa os 10 KPIs e salva os resultados
│   ├── simulate_changes.py         # alterações simuladas no AdventureWorks
│   └── setup_dw.py                 # executa o DDL
├── ddl/01_ddl_data_warehouse.sql   # criação dos schemas staging e dw
├── sql_kpis/02_kpis_sql.sql        # SQL dos 10 indicadores
├── diagrama/                       # diagrama do Star Schema (draw.io, PNG, PDF)
├── docs/
│   ├── dicionario_dados_dw.md      # dicionário de dados
│   ├── img/                        # prints das DAGs no Airflow
│   └── resultados/resultado_kpis.md# exemplo de saída dos KPIs
└── output/                         # gerado na execução (CSV/MD dos KPIs)
```

## 3. Como executar

**Pré-requisitos:** Docker Desktop (ou Docker Engine + Compose v2) com pelo
menos **6 GB de RAM** livres para os containers e acesso à internet no
primeiro build. O backup do AdventureWorks e o driver ODBC são baixados nesse build.

```bash
git clone https://github.com/stoffeu/adventureworks-dw-etl.git
```

```bash
cd adventureworks-dw-etl
```

```bash
docker compose up -d --build
```

O primeiro build leva alguns minutos. Acompanhe com `docker compose ps` até
todos os serviços aparecerem como `healthy`. O SQL Server só fica saudável
depois que o AdventureWorks é restaurado.

Depois, abra **http://localhost:8080** e entre com usuário `airflow`, senha `airflow`.

> **Linux:** para evitar erro de permissão nas pastas `logs/` e `output/`, rode
> `echo "AIRFLOW_UID=$(id -u)" > .env` antes do `docker compose up`.
>
> **Mac com Apple Silicon (M1/M2/M3):** a imagem do SQL Server é apenas amd64.
> Habilite em Docker Desktop → Settings → General → *Use Rosetta for x86/amd64 emulation*.

### Roteiro de demonstração (carga full → incremental)

1. **Carga inicial (full):** na lista de DAGs, ative (toggle) e dispare (▶)
   `adventureworks_dw_etl_incremental`. Como os watermarks começam em
   `1900-01-01`, toda a base é carregada (≈121 mil itens de pedido na fato).
2. **Execução sem alterações:** dispare a DAG de novo. Todas as extrações
   retornam **0 linhas** e nada é regravado no DW.
3. **Execução com alterações:** ative e dispare `adventureworks_simulate_oltp_changes`.
   Ela insere pedidos novos no AdventureWorks, altera um item de pedido antigo,
   reajusta o preço de um produto e altera o nome de um cliente. No fim, ela dispara
   a ETL, que processa **apenas** essas linhas.
4. **Voltar ao início (opcional):** `adventureworks_dw_reset` recria o DW e zera os watermarks.

Para comprovar, consulte o log de cargas (seção 6) ou os logs de cada task no Airflow.

## 4. DAG principal: `adventureworks_dw_etl_incremental`

Agendada `@daily` (`catchup=False`, `max_active_runs=1`, 2 *retries* por task).

![Grupo de extração](docs/img/02b_dag_grupo_extract_staging.png)
![Grupo de dimensões](docs/img/02c_dag_grupo_load_dimensions.png)

| Task / grupo | O que faz | Depende de |
|---|---|---|
| `inicio` | Marcador de início (EmptyOperator) | — |
| `verificar_conexoes` | Testa o SQL Server e confirma que os schemas `dw`/`staging` existem | `inicio` |
| `extract_staging.extract_<tabela>` (15 tasks paralelas) | Lê da origem só as linhas com `ModifiedDate > watermark`, faz upsert no staging e avança o watermark na mesma transação | `verificar_conexoes` |
| `load_dimensions.load_dim_date` | Gera as datas do 1º ao último ano dos pedidos (só insere datas novas) | extração de `SalesOrderHeader` |
| `load_dimensions.load_dim_product` | Produto + subcategoria + categoria (desnormalizado) | extrações de `Product`, `ProductSubcategory`, `ProductCategory` |
| `load_dimensions.load_dim_customer` | Cliente + pessoa/loja + endereço/estado/país | 7 extrações (`Customer`, `Person`, `Store`, `Address`, ...) |
| `load_dimensions.load_dim_sales_territory` | Território de vendas | extração de `SalesTerritory` |
| `load_dimensions.load_dim_sales_person` | Vendedor (+ membro "unknown" `-1` para vendas online) | extrações de `SalesPerson`, `Person` |
| `load_dimensions.load_dim_promotion` | Promoções / ofertas especiais | extração de `SpecialOffer` |
| `load_fact_sales` | Lookup das chaves substitutas e upsert incremental na fato | todas as dimensões + extrações de `SalesOrderHeader`, `SalesOrderDetail`, `Product` |
| `data_quality_checks` | Confere se todos os itens foram carregados, se a receita da fato bate com a do staging, se há duplicidades e métricas negativas | `load_fact_sales` |
| `calculate_kpis` | Executa os 10 KPIs de `sql_kpis/02_kpis_sql.sql`, mostra no log e salva CSV/MD em `output/kpis/` | `data_quality_checks` |
| `fim` | Marcador de fim | `calculate_kpis` |

Cada dimensão depende **apenas** das extrações que usa. Assim, por exemplo,
`load_dim_promotion` começa assim que `extract_sales_specialoffer` termina,
sem esperar as tabelas grandes de pedidos. A fato espera todas as dimensões,
porque precisa das chaves substitutas.

## 5. Estratégia de ETL incremental

1. **Extração por watermark (Change Data Capture por timestamp).** Todas as
   tabelas do AdventureWorks têm a coluna `ModifiedDate`. A tabela
   `staging.etl_control` guarda, para cada tabela de origem, o maior
   `ModifiedDate` já extraído. A consulta na origem é
   `WHERE ModifiedDate > CAST(? AS DATETIME)`. O `CAST` evita reler a mesma
   linha por causa da diferença de precisão entre o `DATETIME` do SQL Server
   e o `TIMESTAMP` do PostgreSQL.
2. **Upsert no staging.** `INSERT ... ON CONFLICT DO UPDATE` pela chave
   primária da origem. Linhas novas entram e linhas alteradas são sobrescritas.
   O upsert e o avanço do watermark ficam na **mesma transação**: se a task
   falhar, nada é confirmado e a próxima tentativa reprocessa o mesmo intervalo.
3. **Dimensões (SCD Tipo 1).** `source_modified_date` guarda o maior
   `ModifiedDate` entre as tabelas que formam a dimensão. Só são gravadas as
   linhas cuja chave natural não existe no DW ou cuja data na origem é mais
   recente que a gravada.
4. **Fato.** Usa a mesma regra, com a chave natural
   `(sales_order_id, sales_order_detail_id)` e o maior `ModifiedDate` entre
   item e cabeçalho do pedido. Itens novos são inseridos e itens alterados
   são atualizados (`RETURNING (xmax = 0)` separa as duas contagens no log).
5. **Idempotência.** Reexecutar a DAG sem mudanças na origem não altera o
   DW, o que é comprovado pelo log com 0 linhas.

**Limitação conhecida:** exclusões físicas no OLTP não alteram
`ModifiedDate`, então não são capturadas por essa estratégia. Seria preciso
usar CDC nativo do SQL Server ou exclusão lógica.

## 6. Consultas úteis para comprovar o incremental

Conexão ao DW (DBeaver/pgAdmin): host `localhost`, porta `5439`, banco
`adworks_db`, usuário `postgres`, senha `123`.

```sql
-- Linhas afetadas por task em cada execução da DAG
SELECT dag_run_id, task_name, rows_affected, logged_at
FROM staging.etl_load_log
WHERE rows_affected > 0
ORDER BY log_id DESC;

-- Watermark atual de cada tabela de origem
SELECT * FROM staging.etl_control ORDER BY source_table;

-- Itens da fato inseridos/alterados pela simulação
SELECT * FROM dw.fact_sales WHERE source_modified_date > '2020-01-01';
```

Resultado obtido no teste do ambiente:

| Execução | extract `SalesOrderDetail` | `dim_customer` | `dim_product` | `fact_sales` |
|---|---|---|---|---|
| 1ª (full) | 121.317 | 19.820 | 504 | 121.317 inseridas |
| 2ª (sem mudanças) | 0 | 0 | 0 | 0 |
| após simulação (3 pedidos) | 7 | 1 | 1 | 6 inseridas + 1 atualizada |

Conexão à origem (SQL Server): `localhost,1433`, usuário `sa`, senha
`AdvWorks@2025`, banco `AdventureWorks2016`.

## 7. Modelo dimensional e indicadores

* Diagrama: [`diagrama/star_schema_diagram.png`](diagrama/star_schema_diagram.png)
* Dicionário de dados: [`docs/dicionario_dados_dw.md`](docs/dicionario_dados_dw.md)
* **Grão da fato:** um item de pedido de venda (uma linha de `Sales.SalesOrderDetail`).
* KPIs (SQL): [`sql_kpis/02_kpis_sql.sql`](sql_kpis/02_kpis_sql.sql). Exemplo de resultado em
  [`docs/resultados/resultado_kpis.md`](docs/resultados/resultado_kpis.md).

| # | Indicador |
|---|---|
| 1 | Receita total por período (mês/ano) |
| 2 | Ticket médio por pedido |
| 3 | Quantidade vendida por categoria |
| 4 | Top 10 produtos por receita |
| 5 | Receita por território |
| 6 | Desempenho por vendedor |
| 7 | Receita por canal (online × revenda) |
| 8 | Impacto de descontos/promoções |
| 9 | Margem bruta estimada por categoria |
| 10 | Novos clientes por período |

## 8. Comandos úteis

```bash
docker compose logs -f airflow-scheduler
```

```bash
docker compose down
```

Para apagar **todos** os dados (AdventureWorks, DW e Airflow) e começar do zero:

```bash
docker compose down -v
```
