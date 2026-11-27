# Resultados dos indicadores

_Gerado em 27/11/2026 23:35:44 pela DAG do Airflow._


## KPI 1 — Receita total de vendas por período (mês/ano)

|   year |   month | month_name   |   receita_total |
|--------|---------|--------------|-----------------|
|   2011 |       5 | Maio         |      503,805.92 |
|   2011 |       6 | Junho        |      458,910.82 |
|   2011 |       7 | Julho        |    2,044,600.00 |
|   2011 |       8 | Agosto       |    2,495,816.73 |
|   2011 |       9 | Setembro     |      502,073.85 |
|   2011 |      10 | Outubro      |    4,588,761.82 |
|   2011 |      11 | Novembro     |      737,839.82 |
|   2011 |      12 | Dezembro     |    1,309,863.25 |
|   2012 |       1 | Janeiro      |    3,970,627.28 |
|   2012 |       2 | Fevereiro    |    1,475,426.91 |
|   2012 |       3 | Março        |    2,975,748.24 |
|   2012 |       4 | Abril        |    1,634,600.80 |
|   2012 |       5 | Maio         |    3,074,602.82 |
|   2012 |       6 | Junho        |    4,099,354.36 |
|   2012 |       7 | Julho        |    3,417,953.87 |

_... 24 linha(s) a mais no CSV._


## KPI 2 — Ticket médio por pedido

|   ticket_medio |
|----------------|
|       3,491.04 |


## KPI 3 — Quantidade vendida por categoria de produto

| category_name   |   quantidade_total_vendida |   receita_total |
|-----------------|----------------------------|-----------------|
| Bikes           |                      90272 |   94,655,654.68 |
| Clothing        |                      73670 |    2,120,542.53 |
| Accessories     |                      61935 |    1,272,177.86 |
| Components      |                      49054 |   11,807,808.63 |


## KPI 4 — Top N produtos por receita (exemplo com N = 10)

| product_name            | category_name   |   quantidade_vendida |   receita_total |
|-------------------------|-----------------|----------------------|-----------------|
| Mountain-200 Black, 38  | Bikes           |                 2977 |    4,400,592.80 |
| Mountain-200 Black, 42  | Bikes           |                 2664 |    4,009,494.76 |
| Mountain-200 Silver, 38 | Bikes           |                 2394 |    3,693,678.03 |
| Mountain-200 Silver, 42 | Bikes           |                 2234 |    3,438,478.86 |
| Mountain-200 Silver, 46 | Bikes           |                 2216 |    3,434,256.94 |
| Mountain-200 Black, 46  | Bikes           |                 2111 |    3,309,673.22 |
| Road-250 Black, 44      | Bikes           |                 1642 |    2,516,857.31 |
| Road-250 Black, 48      | Bikes           |                 1498 |    2,347,655.95 |
| Road-250 Black, 52      | Bikes           |                 1245 |    2,012,447.78 |
| Road-150 Red, 56        | Bikes           |                  664 |    1,847,818.63 |


## KPI 5 — Receita por território de vendas

| territory_name   | territory_group   |   receita_total |   qtd_pedidos |
|------------------|-------------------|-----------------|---------------|
| Southwest        | North America     |   24,184,675.93 |          6225 |
| Canada           | North America     |   16,356,734.33 |          4068 |
| Northwest        | North America     |   16,084,942.55 |          4594 |
| Australia        | Pacific           |   10,664,108.03 |          6844 |
| Central          | North America     |    7,909,009.01 |           385 |
| Southeast        | North America     |    7,879,655.07 |           486 |
| United Kingdom   | Europe            |    7,670,721.04 |          3219 |
| France           | Europe            |    7,251,555.65 |          2672 |
| Northeast        | North America     |    6,939,374.48 |           352 |
| Germany          | Europe            |    4,915,407.60 |          2623 |


## KPI 6 — Desempenho de vendas por vendedor

| full_name                | is_unknown_member   |   qtd_pedidos |   receita_total |
|--------------------------|---------------------|---------------|-----------------|
| N/A - Venda Online       | True                |         27661 |   29,367,554.26 |
| Linda Mitchell           | False               |           418 |   10,367,007.43 |
| Jillian Carson           | False               |           473 |   10,065,803.54 |
| Michael Blythe           | False               |           450 |    9,293,903.01 |
| Jae Pak                  | False               |           348 |    8,503,338.65 |
| Tsvi Reiter              | False               |           429 |    7,171,012.75 |
| Shu Ito                  | False               |           243 |    6,427,071.89 |
| José Saraiva             | False               |           271 |    5,926,418.36 |
| Ranjit Varkey Chudukatil | False               |           175 |    4,509,888.93 |
| David Campbell           | False               |           189 |    3,729,945.35 |
| Garrett Vargas           | False               |           234 |    3,610,306.12 |
| Pamela Ansman-Wolfe      | False               |            95 |    3,325,102.60 |
| Tete Mensa-Annan         | False               |           140 |    2,312,545.69 |
| Rachel Valdez            | False               |           130 |    1,827,066.71 |
| Lynn Tsoflias            | False               |           109 |    1,421,810.93 |

_... 3 linha(s) a mais no CSV._


## KPI 7 — Receita por canal de venda (Online vs Revenda)

| canal_venda   |   qtd_pedidos |   receita_total |   pct_receita |
|---------------|---------------|-----------------|---------------|
| Revenda       |          3807 |   80,488,629.43 |         73.27 |
| Online        |         27661 |   29,367,554.26 |         26.73 |


## KPI 8 — Impacto de descontos/promoções na receita

| promotion_type       | description                        |   qtd_itens_vendidos |   receita_bruta_sem_desconto |   receita_liquida_com_desconto |   valor_total_descontado |
|----------------------|------------------------------------|----------------------|------------------------------|--------------------------------|--------------------------|
| New Product          | Touring-1000 Promotion             |                  244 |                   757,657.45 |                     612,324.54 |               145,332.91 |
| Discontinued Product | Mountain-100 Clearance Sale        |                  137 |                   386,042.61 |                     250,927.70 |               135,114.91 |
| New Product          | Touring-3000 Promotion             |                  524 |                   536,310.76 |                     458,091.20 |                78,219.55 |
| Volume Discount      | Volume Discount 11 to 14           |                 3428 |                 4,955,456.43 |                   4,896,451.91 |                59,004.52 |
| Volume Discount      | Volume Discount 15 to 24           |                  606 |                 1,092,256.13 |                   1,037,643.33 |                54,612.80 |
| Excess Inventory     | Road-650 Overstock                 |                   61 |                    71,408.69 |                      49,986.08 |                21,422.61 |
| Discontinued Product | Mountain-500 Silver Clearance Sale |                  169 |                    43,165.24 |                      25,899.14 |                17,266.09 |
| Volume Discount      | Volume Discount 25 to 40           |                   80 |                   137,942.82 |                     124,148.53 |                13,794.28 |
| Seasonal Discount    | Sport Helmet Discount-2003         |                   84 |                    10,706.94 |                       9,100.90 |                 1,606.04 |
| Seasonal Discount    | Sport Helmet Discount-2002         |                   98 |                     8,276.47 |                       7,448.83 |                   827.65 |
| Volume Discount      | Volume Discount 41 to 60           |                    2 |                     2,043.52 |                       1,736.99 |                   306.53 |
| No Discount          | No Discount                        |               115890 |               102,382,424.53 |                 102,382,424.53 |                     0.00 |


## KPI 9 — Margem bruta estimada (receita - custo do produto)

| category_name   |   receita_total |   custo_total |   margem_bruta |   margem_bruta_pct |
|-----------------|-----------------|---------------|----------------|--------------------|
| Bikes           |   94,655,654.68 | 86,717,631.01 |   7,938,023.67 |               8.39 |
| Accessories     |    1,272,177.86 |    635,717.88 |     636,459.98 |              50.03 |
| Components      |   11,807,808.63 | 11,315,787.03 |     492,021.60 |               4.17 |
| Clothing        |    2,120,542.53 |  1,811,660.36 |     308,882.17 |              14.57 |


## KPI 10 — Novos clientes por período (primeira compra de cada cliente)

|   year |   month | month_name   |   qtd_novos_clientes |
|--------|---------|--------------|----------------------|
|   2011 |       5 | Maio         |                   43 |
|   2011 |       6 | Junho        |                  141 |
|   2011 |       7 | Julho        |                  231 |
|   2011 |       8 | Agosto       |                  214 |
|   2011 |       9 | Setembro     |                  157 |
|   2011 |      10 | Outubro      |                  200 |
|   2011 |      11 | Novembro     |                  230 |
|   2011 |      12 | Dezembro     |                  190 |
|   2012 |       1 | Janeiro      |                  194 |
|   2012 |       2 | Fevereiro    |                  182 |
|   2012 |       3 | Março        |                  219 |
|   2012 |       4 | Abril        |                  203 |
|   2012 |       5 | Maio         |                  265 |
|   2012 |       6 | Junho        |                  330 |
|   2012 |       7 | Julho        |                  345 |

_... 23 linha(s) a mais no CSV._
