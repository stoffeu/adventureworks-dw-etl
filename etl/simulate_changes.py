"""
Simulação de movimentação no OLTP (AdventureWorks / SQL Server).

Gera inserções e atualizações reais na base de origem, sempre com
ModifiedDate = GETDATE(), para comprovar que a ETL incremental captura
somente o que é novo ou foi modificado:

  * novos pedidos (SalesOrderHeader + SalesOrderDetail)  -> INSERT na fato
  * alteração de quantidade em item de pedido antigo     -> UPDATE na fato
  * reajuste de preço de um produto                      -> UPDATE na dim_product
  * alteração de sobrenome de um cliente pessoa física   -> UPDATE na dim_customer
"""
import logging

from etl.db_connections import get_sqlserver_connection

log = logging.getLogger(__name__)


INSERT_HEADER_SQL = """
SET NOCOUNT ON;
INSERT INTO Sales.SalesOrderHeader (
    RevisionNumber, OrderDate, DueDate, ShipDate, Status, OnlineOrderFlag,
    PurchaseOrderNumber, AccountNumber, CustomerID, SalesPersonID, TerritoryID,
    BillToAddressID, ShipToAddressID, ShipMethodID, CreditCardID,
    CreditCardApprovalCode, SubTotal, TaxAmt, Freight, Comment, ModifiedDate
)
SELECT TOP 1
    0, GETDATE(), DATEADD(DAY, 12, GETDATE()), DATEADD(DAY, 7, GETDATE()), 5, OnlineOrderFlag,
    PurchaseOrderNumber, AccountNumber, CustomerID, SalesPersonID, TerritoryID,
    BillToAddressID, ShipToAddressID, ShipMethodID, CreditCardID,
    CreditCardApprovalCode, 0, 0, 0, 'Pedido simulado - demonstracao ETL incremental', GETDATE()
FROM Sales.SalesOrderHeader
ORDER BY NEWID();
SELECT CAST(SCOPE_IDENTITY() AS INT);
"""

INSERT_DETAIL_SQL = """
SET NOCOUNT ON;
INSERT INTO Sales.SalesOrderDetail (
    SalesOrderID, CarrierTrackingNumber, OrderQty, ProductID,
    SpecialOfferID, UnitPrice, UnitPriceDiscount, ModifiedDate
)
SELECT TOP (?)
    ?, NULL, ABS(CHECKSUM(NEWID())) % 4 + 1, p.ProductID,
    1, p.ListPrice, 0, GETDATE()
FROM Production.Product p
JOIN Sales.SpecialOfferProduct sop
     ON sop.ProductID = p.ProductID AND sop.SpecialOfferID = 1
WHERE p.ListPrice > 0 AND p.SellEndDate IS NULL
ORDER BY NEWID();
"""

UPDATE_HEADER_TOTALS_SQL = """
SET NOCOUNT ON;
UPDATE h SET
    TaxAmt = ROUND(h.SubTotal * 0.08, 4),
    Freight = ROUND(h.SubTotal * 0.025, 4),
    ModifiedDate = GETDATE()
FROM Sales.SalesOrderHeader h
WHERE h.SalesOrderID = ?;
"""


def insert_new_orders(num_orders: int = 3, max_lines: int = 3) -> list:
    """Cria pedidos novos copiando cliente/endereços de um pedido existente aleatório."""
    num_orders = int(num_orders)
    conn = get_sqlserver_connection()
    created = []
    try:
        cur = conn.cursor()
        for i in range(num_orders):
            cur.execute(INSERT_HEADER_SQL)
            order_id = cur.fetchone()[0]
            lines = (i % max_lines) + 1
            cur.execute(INSERT_DETAIL_SQL, lines, order_id)
            cur.execute(UPDATE_HEADER_TOTALS_SQL, order_id)
            created.append(order_id)
            log.info("Pedido %d criado com %d item(ns).", order_id, lines)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return created


def update_existing_order_line() -> dict:
    """Aumenta em 1 a quantidade de um item de pedido histórico (gera UPDATE na fato)."""
    conn = get_sqlserver_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SET NOCOUNT ON;
            DECLARE @id TABLE (SalesOrderID INT, SalesOrderDetailID INT);
            INSERT INTO @id
            SELECT TOP 1 SalesOrderID, SalesOrderDetailID
            FROM Sales.SalesOrderDetail
            WHERE ModifiedDate < '2015-01-01'
            ORDER BY NEWID();

            UPDATE d SET OrderQty = d.OrderQty + 1, ModifiedDate = GETDATE()
            FROM Sales.SalesOrderDetail d JOIN @id i
              ON d.SalesOrderID = i.SalesOrderID AND d.SalesOrderDetailID = i.SalesOrderDetailID;

            SELECT d.SalesOrderID, d.SalesOrderDetailID, d.OrderQty
            FROM Sales.SalesOrderDetail d JOIN @id i
              ON d.SalesOrderID = i.SalesOrderID AND d.SalesOrderDetailID = i.SalesOrderDetailID;
        """)
        order_id, detail_id, qty = cur.fetchone()
        conn.commit()
        log.info("Item %d/%d atualizado: nova quantidade = %d.", order_id, detail_id, qty)
        return {"sales_order_id": order_id, "sales_order_detail_id": detail_id, "order_qty": qty}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_product_price(pct: float = 5.0) -> dict:
    """Reajusta o ListPrice de um produto vendável (gera UPDATE na dim_product)."""
    pct = float(pct)
    conn = get_sqlserver_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SET NOCOUNT ON;
            DECLARE @pid INT = (SELECT TOP 1 ProductID FROM Production.Product
                                WHERE ListPrice > 0 AND SellEndDate IS NULL ORDER BY NEWID());
            UPDATE Production.Product
               SET ListPrice = ROUND(ListPrice * (1 + ? / 100.0), 2), ModifiedDate = GETDATE()
             WHERE ProductID = @pid;
            SELECT ProductID, Name, ListPrice FROM Production.Product WHERE ProductID = @pid;
        """, pct)
        pid, name, price = cur.fetchone()
        conn.commit()
        log.info("Produto %d (%s) com novo preço de lista %.2f.", pid, name, price)
        return {"product_id": pid, "name": name, "list_price": float(price)}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_customer_name() -> dict:
    """Altera o sobrenome de um cliente pessoa física (gera UPDATE na dim_customer)."""
    conn = get_sqlserver_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SET NOCOUNT ON;
            DECLARE @bid INT = (SELECT TOP 1 c.PersonID FROM Sales.Customer c
                                WHERE c.PersonID IS NOT NULL AND c.StoreID IS NULL
                                ORDER BY NEWID());
            UPDATE Person.Person
               SET LastName = LEFT(LastName + ' (atualizado)', 50), ModifiedDate = GETDATE()
             WHERE BusinessEntityID = @bid AND LastName NOT LIKE '%(atualizado)';
            SELECT p.BusinessEntityID, p.FirstName, p.LastName
            FROM Person.Person p WHERE p.BusinessEntityID = @bid;
        """)
        bid, first, last = cur.fetchone()
        conn.commit()
        log.info("Pessoa %d renomeada para %s %s.", bid, first, last)
        return {"business_entity_id": bid, "name": f"{first} {last}"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
