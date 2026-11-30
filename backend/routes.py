from fastapi import APIRouter, Depends, HTTPException, Response

from .auth import authorized, permissions, workspace_id
from .database import catalog_name_key, catalog_name_keys, lock_workspace, rows, session, warehouse_capacity
from .schemas import (
    BomComponent, Identifier, Order, OrderLine, OrderStatus, Product, Shipment, ShipmentLine,
    ShipmentStatus, Stock, Supplier, Warehouse, WarehouseCreate,
)

api = APIRouter(prefix="/api", dependencies=[Depends(authorized)])
Workspace = Depends(workspace_id)


def required(value):
    if value is None:
        raise HTTPException(404, "Không tìm thấy bản ghi.")
    return value


def check_capacity(warehouse, stock, capacity=None):
    limit = warehouse["capacity"] if capacity is None else capacity
    if stock > limit:
        raise HTTPException(409,
                            f"Kho {warehouse['warehouse_id']} sẽ có {int(stock)} đơn vị, vượt sức chứa {limit}.")


def register_catalog(path, table, model, create_model=None):
    create_model = create_model or model
    columns = list(model.model_fields)
    id_column, *editable = columns
    selection = ", ".join(columns)
    assignments = ", ".join(f"{name} = %s" for name in editable)
    placeholders = ", ".join(["%s"] * (len(columns) + 1))
    label = {"warehouse": "kho", "supplier": "nhà cung cấp"}.get(table)

    def check_name(cursor, wid, payload, exclude_id=None):
        if label is None:
            return
        lock_workspace(cursor, wid)
        name = getattr(payload, f"{table}_name")
        if catalog_name_key(name) in catalog_name_keys(cursor, wid, table, exclude_id):
            raise HTTPException(409, f"Tên {label} đã tồn tại trong workspace này.")

    @api.get(path, name=f"list_{table}", tags=[table])
    def list_records(wid: int = Workspace):
        return rows(f"SELECT {selection} FROM {table} WHERE workspace_id = %s ORDER BY {id_column}", (wid,))

    @api.post(path, name=f"create_{table}", tags=[table], status_code=201)
    def create_record(payload: create_model, wid: int = Workspace):
        with session() as cursor:
            check_name(cursor, wid, payload)
            cursor.execute(
                f"INSERT INTO {table} (workspace_id, {selection}) VALUES ({placeholders})",
                (wid, *(getattr(payload, column) for column in columns)),
            )
        return payload

    @api.put(path + "/{record_id}", name=f"update_{table}", tags=[table])
    def update_record(record_id: Identifier, payload: model, wid: int = Workspace):
        if record_id != getattr(payload, id_column):
            raise HTTPException(422, "Không thể đổi mã của bản ghi.")
        with session() as cursor:
            check_name(cursor, wid, payload, record_id)
            if table == "warehouse":
                warehouse = required(next(iter(warehouse_capacity(cursor, wid, record_id)), None))
                check_capacity(warehouse, warehouse["stock"], payload.capacity)
            cursor.execute(f"SELECT {id_column} FROM {table} WHERE workspace_id = %s AND {id_column} = %s FOR UPDATE", (wid, record_id))
            required(cursor.fetchone())
            cursor.execute(
                f"UPDATE {table} SET {assignments} WHERE workspace_id = %s AND {id_column} = %s",
                (*[getattr(payload, name) for name in editable], wid, record_id),
            )
        return payload

    @api.delete(path + "/{record_id}", name=f"delete_{table}", tags=[table], status_code=204)
    def delete_record(record_id: Identifier, wid: int = Workspace):
        with session() as cursor:
            cursor.execute(f"DELETE FROM {table} WHERE workspace_id = %s AND {id_column} = %s", (wid, record_id))
            if not cursor.rowcount:
                required(None)
        return Response(status_code=204)


register_catalog("/warehouses", "warehouse", Warehouse, WarehouseCreate)
register_catalog("/products", "product", Product)
register_catalog("/suppliers", "supplier", Supplier)


@api.get("/dashboard", tags=["dashboard"])
def dashboard(user=Depends(authorized)):
    readable = permissions(user)["read"]
    wid = user["workspace_id"]
    with session() as cursor:
        cursor.execute("""
            SELECT (SELECT COUNT(*) FROM warehouse WHERE workspace_id = %s) AS warehouses,
                   (SELECT COUNT(*) FROM product WHERE workspace_id = %s) AS products,
                   (SELECT COALESCE(SUM(quantity_on_hand), 0) FROM inventory WHERE workspace_id = %s) AS stock,
                   (SELECT COUNT(*) FROM shipment WHERE workspace_id = %s) AS shipments,
                   (SELECT COUNT(*) FROM restock_alert WHERE workspace_id = %s AND status = 'Pending') AS alerts
        """, (wid,) * 5)
        metrics = cursor.fetchone()
        cursor.execute("""
            SELECT w.warehouse_id, w.warehouse_name, COALESCE(SUM(i.quantity_on_hand), 0) AS stock
            FROM warehouse w LEFT JOIN inventory i ON i.workspace_id = w.workspace_id AND i.warehouse_id = w.warehouse_id
            WHERE w.workspace_id = %s
            GROUP BY w.warehouse_id, w.warehouse_name ORDER BY stock DESC, w.warehouse_id
        """, (wid,))
        by_warehouse = cursor.fetchall()
        cursor.execute("SELECT status, COUNT(*) AS total FROM shipment WHERE workspace_id = %s GROUP BY status", (wid,))
        shipment_status = cursor.fetchall()
    if "shipments" not in readable:
        del metrics["shipments"]
        shipment_status = []
    if "alerts" not in readable:
        del metrics["alerts"]
    if "warehouses" not in readable:
        del metrics["warehouses"]
        by_warehouse = []
    return {"metrics": metrics, "by_warehouse": by_warehouse, "shipment_status": shipment_status,
            "alerts": alert_rows(wid, limit=5, status="Pending") if "alerts" in readable else []}


@api.get("/products/{product_id}/bom", tags=["product"])
def product_bom(product_id: Identifier, wid: int = Workspace):
    required(next(iter(rows("SELECT product_id FROM product WHERE workspace_id = %s AND product_id = %s", (wid, product_id))), None))
    return rows("""
        WITH RECURSIVE bom AS (
            SELECT parent_product_id, child_component_id, quantity_required, 1 AS depth,
                   CAST(quantity_required AS DECIMAL(65, 0)) AS total_quantity,
                   JSON_ARRAY(parent_product_id, child_component_id) AS path
            FROM product_structure WHERE workspace_id = %s AND parent_product_id = %s
            UNION ALL
            SELECT ps.parent_product_id, ps.child_component_id, ps.quantity_required, b.depth + 1,
                   b.total_quantity * ps.quantity_required, JSON_ARRAY_APPEND(b.path, '$', ps.child_component_id)
            FROM product_structure ps JOIN bom b ON b.child_component_id = ps.parent_product_id
            WHERE ps.workspace_id = %s AND NOT JSON_CONTAINS(b.path, JSON_QUOTE(ps.child_component_id))
        )
        SELECT b.parent_product_id, b.child_component_id, p.product_name, p.unit,
               b.quantity_required, CAST(b.total_quantity AS CHAR) AS total_quantity, b.depth
        FROM bom b JOIN product p ON p.workspace_id = %s AND p.product_id = b.child_component_id
        ORDER BY b.depth, b.parent_product_id, b.child_component_id
    """, (wid, product_id, wid, wid))


@api.post("/products/{product_id}/bom", tags=["product"], status_code=201)
def add_bom_component(product_id: Identifier, payload: BomComponent, wid: int = Workspace):
    with session() as cursor:
        cursor.execute("SELECT workspace_id FROM workspace WHERE workspace_id = %s FOR UPDATE", (wid,))
        required(cursor.fetchone())
        cursor.execute("SELECT product_id FROM product WHERE workspace_id = %s AND product_id = %s", (wid, product_id))
        parent = required(cursor.fetchone())["product_id"]
        cursor.execute(
            "SELECT product_id FROM product WHERE workspace_id = %s AND product_id = %s",
            (wid, payload.child_component_id),
        )
        child = required(cursor.fetchone())["product_id"]
        if parent == child:
            raise HTTPException(422, "Không thể chọn chính sản phẩm này làm linh kiện.")
        cursor.execute("""
            SELECT 1 FROM product_structure
            WHERE workspace_id = %s AND parent_product_id = %s AND child_component_id = %s
        """, (wid, parent, child))
        if cursor.fetchone():
            raise HTTPException(409, "Linh kiện này đã có trong BOM trực tiếp.")
        cursor.execute("""
            INSERT INTO product_structure (workspace_id, parent_product_id, child_component_id, quantity_required)
            VALUES (%s, %s, %s, %s)
        """, (wid, parent, child, payload.quantity_required))
    return {"parent_product_id": parent, "child_component_id": child, "quantity_required": payload.quantity_required}


@api.get("/inventory", tags=["inventory"])
def inventory(warehouse_id: Identifier | None = None, wid: int = Workspace):
    return rows("""
        SELECT v.*, i.last_updated, p.unit FROM vw_inventory_status v
        JOIN inventory i ON i.workspace_id = v.workspace_id AND i.warehouse_id = v.warehouse_id AND i.product_id = v.product_id
        JOIN product p ON p.workspace_id = v.workspace_id AND p.product_id = v.product_id
        WHERE v.workspace_id = %s AND (%s IS NULL OR v.warehouse_id = %s)
        ORDER BY v.warehouse_id, v.product_id
    """, (wid, warehouse_id, warehouse_id))


@api.put("/inventory/{warehouse_id}/{product_id}", tags=["inventory"])
def set_stock(warehouse_id: Identifier, product_id: Identifier, payload: Stock, wid: int = Workspace):
    with session() as cursor:
        lock_workspace(cursor, wid)
        warehouse = required(next(iter(warehouse_capacity(cursor, wid, warehouse_id)), None))
        cursor.execute("""
            SELECT quantity_on_hand FROM inventory
            WHERE workspace_id = %s AND warehouse_id = %s AND product_id = %s
        """, (wid, warehouse_id, product_id))
        previous = cursor.fetchone()
        old_quantity = previous["quantity_on_hand"] if previous else 0
        if payload.quantity_on_hand > old_quantity:
            check_capacity(warehouse, warehouse["stock"] - old_quantity + payload.quantity_on_hand)
        cursor.execute("""
            INSERT INTO inventory (workspace_id, warehouse_id, product_id, quantity_on_hand)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE quantity_on_hand = %s
        """, (wid, warehouse_id, product_id, payload.quantity_on_hand, payload.quantity_on_hand))
    return payload


def alert_rows(wid, limit=None, status=None):
    return rows("""
        SELECT a.*, w.warehouse_name, p.product_name, p.min_reorder_level, i.quantity_on_hand
        FROM restock_alert a
        JOIN warehouse w ON w.workspace_id = a.workspace_id AND w.warehouse_id = a.warehouse_id
        JOIN product p ON p.workspace_id = a.workspace_id AND p.product_id = a.product_id
        JOIN inventory i ON i.workspace_id = a.workspace_id AND i.warehouse_id = a.warehouse_id AND i.product_id = a.product_id
        WHERE a.workspace_id = %s AND (%s IS NULL OR a.status = %s)
        ORDER BY (a.status = 'Pending') DESC, a.alert_date DESC, a.alert_id
        LIMIT %s
    """, (wid, status, status, limit if limit is not None else 18446744073709551615))


@api.get("/alerts", tags=["alerts"])
def alerts(wid: int = Workspace):
    return alert_rows(wid)


@api.get("/orders", tags=["orders"])
def orders(wid: int = Workspace):
    return rows("SELECT * FROM vw_supplier_order_summary WHERE workspace_id = %s ORDER BY order_date DESC, order_id", (wid,))


@api.post("/orders", tags=["orders"], status_code=201)
def create_order(payload: Order, wid: int = Workspace):
    with session() as cursor:
        cursor.execute("INSERT INTO supplier_order (workspace_id, order_id, supplier_id, order_date) VALUES (%s, %s, %s, %s)",
                       (wid, payload.order_id, payload.supplier_id, payload.order_date))
    return {"order_id": payload.order_id}


@api.get("/orders/{order_id}", tags=["orders"])
def order_detail(order_id: Identifier, wid: int = Workspace):
    with session() as cursor:
        cursor.execute("SELECT * FROM vw_supplier_order_summary WHERE workspace_id = %s AND order_id = %s", (wid, order_id))
        item = required(cursor.fetchone())
        cursor.execute("""
            SELECT d.product_id, p.product_name, d.order_quantity, d.unit_price,
                   d.order_quantity * d.unit_price AS line_total
            FROM supplier_order_detail d JOIN product p ON p.workspace_id = d.workspace_id AND p.product_id = d.product_id
            WHERE d.workspace_id = %s AND d.order_id = %s ORDER BY d.product_id
        """, (wid, order_id))
        return {"item": item, "lines": cursor.fetchall()}


@api.get("/shipments", tags=["shipments"])
def shipments(wid: int = Workspace):
    return rows(shipment_query() + " WHERE sh.workspace_id = %s ORDER BY sh.dispatch_date DESC, sh.shipment_id", (wid,))


def shipment_query():
    return """
        SELECT sh.*, src.warehouse_name AS source_name, dest.warehouse_name AS destination_name
        FROM shipment sh JOIN warehouse src ON src.workspace_id = sh.workspace_id AND src.warehouse_id = sh.source_warehouse_id
        JOIN warehouse dest ON dest.workspace_id = sh.workspace_id AND dest.warehouse_id = sh.dest_warehouse_id
    """


@api.post("/shipments", tags=["shipments"], status_code=201)
def create_shipment(payload: Shipment, wid: int = Workspace):
    with session() as cursor:
        cursor.execute("""
            INSERT INTO shipment (workspace_id, shipment_id, tracking_number, source_warehouse_id, dest_warehouse_id,
                                  dispatch_date, estimated_arrival)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (wid, payload.shipment_id, payload.tracking_number, payload.source_warehouse_id,
              payload.dest_warehouse_id, payload.dispatch_date, payload.estimated_arrival))
    return {"shipment_id": payload.shipment_id}


@api.get("/shipments/{shipment_id}", tags=["shipments"])
def shipment_detail(shipment_id: Identifier, wid: int = Workspace):
    with session() as cursor:
        cursor.execute(shipment_query() + " WHERE sh.workspace_id = %s AND sh.shipment_id = %s", (wid, shipment_id))
        item = required(cursor.fetchone())
        cursor.execute("""
            SELECT d.product_id, p.product_name, d.shipped_quantity,
                   COALESCE(i.quantity_on_hand, 0) AS source_stock
            FROM shipment_detail d JOIN product p ON p.workspace_id = d.workspace_id AND p.product_id = d.product_id
            LEFT JOIN inventory i ON i.workspace_id = d.workspace_id AND i.product_id = d.product_id AND i.warehouse_id = %s
            WHERE d.workspace_id = %s AND d.shipment_id = %s ORDER BY d.product_id
        """, (item["source_warehouse_id"], wid, shipment_id))
        return {"item": item, "lines": cursor.fetchall()}


def register_workflow(path, table, id_column, status_model, line_model):
    detail_table = f"{table}_detail"
    columns = list(line_model.model_fields)
    assignments = ", ".join(f"{name} = %s" for name in columns)
    placeholders = ", ".join(["%s"] * (3 + len(columns)))

    def locked_parent(cursor, wid, record_id, draft=False):
        cursor.execute(f"SELECT status FROM {table} WHERE workspace_id = %s AND {id_column} = %s FOR UPDATE", (wid, record_id))
        parent = required(cursor.fetchone())
        if draft and parent["status"] != "Pending":
            raise HTTPException(409, "Chỉ có thể sửa chi tiết của bản nháp.")

    @api.patch(path + "/{record_id}/status", name=f"set_{table}_status", tags=[table])
    def set_status(record_id: Identifier, payload: status_model, wid: int = Workspace):
        with session() as cursor:
            completing_shipment = table == "shipment" and payload.status == "Completed"
            if completing_shipment:
                lock_workspace(cursor, wid)
            locked_parent(cursor, wid, record_id)
            if completing_shipment:
                cursor.execute("""
                    SELECT sh.dest_warehouse_id, COALESCE(SUM(sd.shipped_quantity), 0) AS incoming
                    FROM shipment sh LEFT JOIN shipment_detail sd
                      ON sd.workspace_id = sh.workspace_id AND sd.shipment_id = sh.shipment_id
                    WHERE sh.workspace_id = %s AND sh.shipment_id = %s AND sh.status = 'In-Transit'
                    GROUP BY sh.dest_warehouse_id
                """, (wid, record_id))
                incoming = cursor.fetchone()
                if incoming and incoming["incoming"]:
                    warehouse = required(next(iter(warehouse_capacity(cursor, wid, incoming["dest_warehouse_id"])), None))
                    check_capacity(warehouse, warehouse["stock"] + incoming["incoming"])
            cursor.execute(f"UPDATE {table} SET status = %s WHERE workspace_id = %s AND {id_column} = %s", (payload.status, wid, record_id))
        return payload

    @api.put(path + "/{record_id}/lines/{product_id}", name=f"set_{table}_line", tags=[table])
    def set_line(record_id: Identifier, product_id: Identifier, payload: line_model, wid: int = Workspace):
        values = tuple(getattr(payload, column) for column in columns)
        with session() as cursor:
            locked_parent(cursor, wid, record_id, draft=True)
            cursor.execute(
                f"INSERT INTO {detail_table} (workspace_id, {id_column}, product_id, {', '.join(columns)}) "
                f"VALUES ({placeholders}) ON DUPLICATE KEY UPDATE {assignments}",
                (wid, record_id, product_id, *values, *values),
            )
        return payload

    @api.delete(path + "/{record_id}/lines/{product_id}", name=f"delete_{table}_line", tags=[table], status_code=204)
    def delete_line(record_id: Identifier, product_id: Identifier, wid: int = Workspace):
        with session() as cursor:
            locked_parent(cursor, wid, record_id, draft=True)
            cursor.execute(f"DELETE FROM {detail_table} WHERE workspace_id = %s AND {id_column} = %s AND product_id = %s", (wid, record_id, product_id))
            if not cursor.rowcount:
                required(None)
        return Response(status_code=204)


register_workflow("/orders", "supplier_order", "order_id", OrderStatus, OrderLine)
register_workflow("/shipments", "shipment", "shipment_id", ShipmentStatus, ShipmentLine)
