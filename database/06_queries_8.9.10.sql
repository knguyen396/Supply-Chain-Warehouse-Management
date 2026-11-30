USE supply_chain_g3_workspaces;

SET @workspace_id = COALESCE(@workspace_id, (SELECT MIN(workspace_id) FROM workspace WHERE name = 'Demo G3'));

SELECT
    p.product_id,
    p.product_name,
    p.unit,
    p.unit_price
FROM product p
WHERE p.workspace_id = @workspace_id AND NOT EXISTS (
    SELECT 1
    FROM supplier_order_detail sod
    WHERE sod.workspace_id = p.workspace_id AND sod.product_id = p.product_id
)
ORDER BY p.product_id;

WITH warehouse_totals AS (
    SELECT
        w.warehouse_id,
        w.warehouse_name,
        SUM(COALESCE(i.quantity_on_hand, 0)) AS total_inventory_quantity
    FROM warehouse w
    LEFT JOIN inventory i
        ON w.workspace_id = i.workspace_id AND w.warehouse_id = i.warehouse_id
    WHERE w.workspace_id = @workspace_id
    GROUP BY
        w.warehouse_id,
        w.warehouse_name
)
SELECT
    warehouse_id,
    warehouse_name,
    total_inventory_quantity
FROM warehouse_totals
WHERE total_inventory_quantity = (
    SELECT MAX(total_inventory_quantity)
    FROM warehouse_totals
)
ORDER BY warehouse_id;

SELECT
    p.product_id,
    p.product_name,
    COALESCE(SUM(CASE WHEN sh.status = 'Completed' THEN sd.shipped_quantity ELSE 0 END), 0) AS total_shipped_quantity,
    RANK() OVER (
        ORDER BY COALESCE(SUM(CASE WHEN sh.status = 'Completed' THEN sd.shipped_quantity ELSE 0 END), 0) DESC
    ) AS product_rank
FROM product p
LEFT JOIN shipment_detail sd
    ON p.workspace_id = sd.workspace_id AND p.product_id = sd.product_id
LEFT JOIN shipment sh
    ON sh.workspace_id = sd.workspace_id AND sh.shipment_id = sd.shipment_id
WHERE p.workspace_id = @workspace_id
GROUP BY
    p.product_id,
    p.product_name
ORDER BY
    product_rank,
    p.product_id;
