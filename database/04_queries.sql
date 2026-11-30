USE supply_chain_g3_workspaces;

SET @workspace_id = COALESCE(@workspace_id, (SELECT MIN(workspace_id) FROM workspace WHERE name = 'Demo G3'));

SELECT
    s.supplier_id,
    s.supplier_name,
    COUNT(o.order_id)                    AS so_don,
    COALESCE(SUM(o.total_amount), 0)     AS tong_gia_tri_mua,
    COALESCE(AVG(o.total_amount), 0)     AS gia_tri_trung_binh_moi_don
FROM supplier AS s
LEFT JOIN supplier_order AS o
    ON o.workspace_id = s.workspace_id AND o.supplier_id = s.supplier_id
   AND o.status <> 'Canceled'
WHERE s.workspace_id = @workspace_id
GROUP BY s.supplier_id, s.supplier_name
ORDER BY tong_gia_tri_mua DESC;

WITH supplier_total AS (
    SELECT
        s.supplier_id,
        s.supplier_name,
        COALESCE(SUM(o.total_amount), 0) AS tong_gia_tri
    FROM supplier AS s
    LEFT JOIN supplier_order AS o
        ON o.workspace_id = s.workspace_id AND o.supplier_id = s.supplier_id
       AND o.status <> 'Canceled'
    WHERE s.workspace_id = @workspace_id
    GROUP BY s.supplier_id, s.supplier_name
)
SELECT
    st.supplier_id,
    st.supplier_name,
    st.tong_gia_tri,
    (SELECT AVG(tong_gia_tri) FROM supplier_total) AS trung_binh_theo_supplier
FROM supplier_total AS st
WHERE st.tong_gia_tri > (SELECT AVG(tong_gia_tri) FROM supplier_total)
ORDER BY st.tong_gia_tri DESC;

SELECT
    w.warehouse_id   AS kho_nguon_id,
    w.warehouse_name AS kho_nguon,
    sh.status        AS trang_thai,
    COUNT(sh.shipment_id) AS so_shipment
FROM shipment AS sh
JOIN warehouse AS w
    ON w.workspace_id = sh.workspace_id AND w.warehouse_id = sh.source_warehouse_id
WHERE sh.workspace_id = @workspace_id
GROUP BY w.warehouse_id, w.warehouse_name, sh.status
ORDER BY w.warehouse_id, sh.status;

SET @root_product_id = _utf8mb4'P001' COLLATE utf8mb4_unicode_ci;

WITH RECURSIVE bom AS (
    SELECT
        ps.parent_product_id,
        ps.child_component_id,
        1                              AS cap,
        ps.quantity_required           AS so_luong_tai_cap,
        CAST(ps.quantity_required AS DECIMAL(65, 0)) AS tong_so_luong_quy_doi,
        JSON_ARRAY(ps.parent_product_id, ps.child_component_id) AS duong_dan
    FROM product_structure AS ps
    WHERE ps.workspace_id = @workspace_id AND ps.parent_product_id = @root_product_id

    UNION ALL

    SELECT
        ps.parent_product_id,
        ps.child_component_id,
        b.cap + 1,
        ps.quantity_required,
        b.tong_so_luong_quy_doi * ps.quantity_required,
        JSON_ARRAY_APPEND(b.duong_dan, '$', ps.child_component_id)
    FROM bom AS b
    JOIN product_structure AS ps
        ON ps.workspace_id = @workspace_id AND ps.parent_product_id = b.child_component_id
    WHERE NOT JSON_CONTAINS(b.duong_dan, JSON_QUOTE(ps.child_component_id))
)
SELECT
    @root_product_id               AS san_pham_goc,
    b.cap,
    b.parent_product_id            AS thanh_phan_cha,
    b.child_component_id           AS thanh_phan_con,
    p.product_name                 AS ten_thanh_phan,
    p.unit,
    b.so_luong_tai_cap,
    b.tong_so_luong_quy_doi,
    b.duong_dan
FROM bom AS b
JOIN product AS p
    ON p.workspace_id = @workspace_id AND p.product_id = b.child_component_id
ORDER BY b.cap, b.parent_product_id, b.child_component_id;
