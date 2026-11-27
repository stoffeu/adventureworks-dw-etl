#!/bin/bash
# Inicia o SQL Server e, se o banco ainda não existir, restaura o AdventureWorks2016.
set -euo pipefail

DB_NAME="${ADVENTUREWORKS_DB:-AdventureWorks2016}"
BAK="/opt/adventureworks/AdventureWorks2016.bak"
SQLCMD="/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P ${MSSQL_SA_PASSWORD} -C -b"

/opt/mssql/bin/sqlservr &
SQL_PID=$!

echo "[adventureworks] aguardando o SQL Server iniciar..."
for i in $(seq 1 90); do
  if $SQLCMD -Q "SELECT 1" > /dev/null 2>&1; then break; fi
  sleep 2
done

if $SQLCMD -h -1 -Q "SET NOCOUNT ON; SELECT CASE WHEN DB_ID('${DB_NAME}') IS NULL THEN 0 ELSE 1 END" | grep -q 1; then
  echo "[adventureworks] banco ${DB_NAME} já existe - restauração ignorada."
else
  echo "[adventureworks] restaurando ${DB_NAME} a partir de ${BAK}..."
  $SQLCMD -Q "
    RESTORE DATABASE [${DB_NAME}] FROM DISK = N'${BAK}'
    WITH MOVE 'AdventureWorks2016_Data' TO '/var/opt/mssql/data/${DB_NAME}_Data.mdf',
         MOVE 'AdventureWorks2016_Log'  TO '/var/opt/mssql/data/${DB_NAME}_Log.ldf',
         RECOVERY, REPLACE, STATS = 25;"
  echo "[adventureworks] restauração concluída."
fi

wait $SQL_PID
