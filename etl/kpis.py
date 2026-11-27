"""
Cálculo dos 10 indicadores (KPIs) a partir do arquivo sql_kpis/02_kpis_sql.sql.

Cada bloco do arquivo começa com um comentário "-- KPI N — Título".
A task executa cada consulta no DW, registra o resultado no log do Airflow
e salva os resultados em output/kpis/ (CSV por KPI + um resumo em Markdown),
material usado na seção "Resultados dos indicadores" do artigo.
"""
import csv
import logging
import os
import re
import unicodedata
from datetime import datetime

from tabulate import tabulate

from etl.config import KPI_SQL_FILE, KPI_OUTPUT_DIR
from etl.db_connections import get_postgres_connection

log = logging.getLogger(__name__)

KPI_HEADER = re.compile(r"^--\s*KPI\s+(\d+)\s*[—-]\s*(.+)$", re.MULTILINE)


def parse_kpi_file(path: str = KPI_SQL_FILE):
    """Divide o arquivo SQL em [(numero, titulo, sql), ...]."""
    with open(path, encoding="utf-8") as f:
        content = f.read()
    matches = list(KPI_HEADER.finditer(content))
    kpis = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        sql = content[m.end():end].strip().rstrip(";")
        kpis.append((int(m.group(1)), m.group(2).strip(), sql))
    return kpis


def _slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[\s-]+", "_", text).strip("_")[:50]


def calculate_kpis(max_rows_log: int = 15) -> dict:
    kpis = parse_kpi_file()
    if len(kpis) != 10:
        raise ValueError(f"Esperados 10 KPIs em {KPI_SQL_FILE}, encontrados {len(kpis)}.")

    os.makedirs(KPI_OUTPUT_DIR, exist_ok=True)
    md_lines = [f"# Resultados dos indicadores\n",
                f"_Gerado em {datetime.now():%d/%m/%Y %H:%M:%S} pela DAG do Airflow._\n"]
    summary = {}

    pg_conn = get_postgres_connection()
    try:
        with pg_conn.cursor() as cur:
            for number, title, sql in kpis:
                cur.execute(sql)
                headers = [d[0] for d in cur.description]
                rows = cur.fetchall()
                summary[f"kpi_{number:02d}"] = len(rows)

                table_txt = tabulate(rows[:max_rows_log], headers=headers,
                                     tablefmt="psql", floatfmt=",.2f")
                log.info("KPI %d — %s (%d linha(s))\n%s", number, title, len(rows), table_txt)

                csv_path = os.path.join(KPI_OUTPUT_DIR, f"kpi_{number:02d}_{_slug(title)}.csv")
                with open(csv_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f, delimiter=";")
                    writer.writerow(headers)
                    writer.writerows(rows)

                md_lines.append(f"\n## KPI {number} — {title}\n")
                md_lines.append(tabulate(rows[:max_rows_log], headers=headers,
                                         tablefmt="github", floatfmt=",.2f"))
                if len(rows) > max_rows_log:
                    md_lines.append(f"\n_... {len(rows) - max_rows_log} linha(s) a mais no CSV._")
                md_lines.append("")
    finally:
        pg_conn.close()

    with open(os.path.join(KPI_OUTPUT_DIR, "resultado_kpis.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    log.info("Resultados salvos em %s", KPI_OUTPUT_DIR)
    return summary
