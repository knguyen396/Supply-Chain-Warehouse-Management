USE supply_chain_g3_workspaces;

CREATE OR REPLACE VIEW vw_inventory_status AS
SELECT
    i.workspace_id,
    w.warehouse_id,
    w.warehouse_name,
    p.product_id,
    p.product_name,
    i.quantity_on_hand,
    p.min_reorder_level,
    CASE
        WHEN i.quantity_on_hand < p.min_reorder_level
            THEN 'Low Stock'
        ELSE 'Sufficient Stock'
    END AS stock_status
FROM inventory i
JOIN warehouse w
    ON i.workspace_id = w.workspace_id AND i.warehouse_id = w.warehouse_id
JOIN product p
    ON i.workspace_id = p.workspace_id AND i.product_id = p.product_id;

CREATE OR REPLACE VIEW vw_supplier_order_summary AS
SELECT
    so.workspace_id,
    so.order_id,
    so.order_date,
    s.supplier_id,
    s.supplier_name,
    so.status,
    COALESCE(od.total_order_value, 0) AS total_order_value
FROM supplier_order so
JOIN supplier s
    ON so.workspace_id = s.workspace_id AND so.supplier_id = s.supplier_id
LEFT JOIN (
    SELECT
        workspace_id,
        order_id,
        SUM(order_quantity * unit_price) AS total_order_value
    FROM supplier_order_detail
    GROUP BY workspace_id, order_id
) od
    ON so.workspace_id = od.workspace_id AND so.order_id = od.order_id;
