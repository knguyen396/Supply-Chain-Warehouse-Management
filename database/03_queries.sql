USE supply_chain_g3_workspaces;

SET @workspace_id = COALESCE(@workspace_id, (SELECT MIN(workspace_id) FROM workspace WHERE name = 'Demo G3'));

SELECT
    p.product_id,
    p.product_name,
    p.unit,
    COUNT(CASE WHEN i.quantity_on_hand > 0 THEN i.warehouse_id END) AS so_kho_dang_chua,
    COALESCE(SUM(i.quantity_on_hand), 0) AS tong_ton_kho
FROM product AS p
LEFT JOIN inventory AS i
    ON i.workspace_id = p.workspace_id AND i.product_id = p.product_id
WHERE p.workspace_id = @workspace_id
GROUP BY p.product_id, p.product_name, p.unit
ORDER BY tong_ton_kho DESC, p.product_id;

SELECT
    w.warehouse_id,
    w.warehouse_name,
    p.product_id,
    p.product_name,
    i.quantity_on_hand                          AS ton_hien_tai,
    p.min_reorder_level                         AS nguong_nhap_lai,
    (p.min_reorder_level - i.quantity_on_hand)  AS so_luong_thieu
FROM inventory AS i
JOIN warehouse AS w
    ON w.workspace_id = i.workspace_id AND w.warehouse_id = i.warehouse_id
JOIN product AS p
    ON p.workspace_id = i.workspace_id AND p.product_id = i.product_id
WHERE i.workspace_id = @workspace_id AND i.quantity_on_hand < p.min_reorder_level
ORDER BY so_luong_thieu DESC, w.warehouse_id, p.product_id;

SELECT
    w.warehouse_id,
    w.warehouse_name,
    COALESCE(SUM(i.quantity_on_hand * p.unit_price), 0) AS tong_gia_tri_ton_kho
FROM warehouse AS w
LEFT JOIN inventory AS i
    ON i.workspace_id = w.workspace_id AND i.warehouse_id = w.warehouse_id
LEFT JOIN product AS p
    ON p.workspace_id = i.workspace_id AND p.product_id = i.product_id
WHERE w.workspace_id = @workspace_id
GROUP BY w.warehouse_id, w.warehouse_name
ORDER BY tong_gia_tri_ton_kho DESC;
