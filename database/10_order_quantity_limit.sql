-- Apply this migration once to an existing supply_chain_g3 database.
-- The preflight query should return no rows before the constraint is tightened.
USE supply_chain_g3;

SELECT order_id, product_id, order_quantity
FROM supplier_order_detail
WHERE order_quantity > 10000;

ALTER TABLE supplier_order_detail
    DROP CHECK chk_order_detail_quantity,
    ADD CONSTRAINT chk_order_detail_quantity
        CHECK (order_quantity BETWEEN 1 AND 10000);
