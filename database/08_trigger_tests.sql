USE supply_chain_g3_workspaces;

DELIMITER $$
CREATE PROCEDURE g3_workspace_trigger_suite()
suite: BEGIN
    DECLARE v_workspace BIGINT UNSIGNED;
    DECLARE v_other BIGINT UNSIGNED;
    DECLARE v_rejected BOOLEAN DEFAULT FALSE;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    IF COALESCE(@g3_allow_test_writes, 0) <> 1 THEN
        SELECT 'Set @g3_allow_test_writes=1 on a disposable database only' AS test, 'SKIPPED' AS result;
        LEAVE suite;
    END IF;
    SELECT IF(COUNT(*) = 1, MIN(workspace_id), NULL) INTO v_workspace FROM workspace WHERE name = 'Demo G3';
    IF v_workspace IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Load exactly one fresh Demo G3 fixture before testing';
    END IF;

    START TRANSACTION;
    INSERT INTO supplier_order(workspace_id,order_id, supplier_id, order_date, status, total_amount) VALUES(v_workspace, 'OT999', 'S001', CURRENT_DATE(), 'Pending', 0);
    INSERT INTO supplier_order_detail(workspace_id,order_id, product_id, order_quantity, unit_price) VALUES(v_workspace, 'OT999', 'P001', 2, 100.00);
    SELECT 'A1: insert total=200' AS test,
           IF(total_amount=200.00,'PASS','FAIL') AS result
    FROM supplier_order WHERE workspace_id = v_workspace AND order_id='OT999';
    UPDATE supplier_order_detail SET order_quantity=3 WHERE workspace_id = v_workspace AND order_id='OT999' AND product_id='P001';
    SELECT 'A2: update total=300' AS test,
           IF(total_amount=300.00,'PASS','FAIL') AS result
    FROM supplier_order WHERE workspace_id = v_workspace AND order_id='OT999';
    DELETE FROM supplier_order_detail WHERE workspace_id = v_workspace AND order_id='OT999' AND product_id='P001';
    SELECT 'A3: delete total=0' AS test,
           IF(total_amount=0.00,'PASS','FAIL') AS result
    FROM supplier_order WHERE workspace_id = v_workspace AND order_id='OT999';
    ROLLBACK;

    START TRANSACTION;
    UPDATE inventory SET quantity_on_hand=15 WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002';
    SELECT 'B1: exactly one pending alert' AS test,
           IF(COUNT(*)=1,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002' AND status='Pending';
    UPDATE inventory SET quantity_on_hand=10 WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002';
    SELECT 'B2: no duplicate pending alert' AS test,
           IF(COUNT(*)=1,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002' AND status='Pending';
    UPDATE inventory SET quantity_on_hand=55 WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002';
    SELECT 'B3: pending alert resolved' AS test,
           IF(COUNT(*)=0,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002' AND status='Pending';
    ROLLBACK;

    START TRANSACTION;
    INSERT INTO inventory(workspace_id,warehouse_id,product_id,quantity_on_hand) VALUES(v_workspace, 'W004','P012',1);
    SELECT 'C: insert low stock' AS test, IF(COUNT(*)=1,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W004' AND product_id='P012' AND status='Pending';
    ROLLBACK;

    START TRANSACTION;
    UPDATE product SET min_reorder_level=60 WHERE workspace_id = v_workspace AND product_id='P002';
    SELECT 'D: threshold increase' AS test,
           IF(COUNT(*)=1,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002' AND status='Pending';
    ROLLBACK;

    START TRANSACTION;
    UPDATE shipment SET status='In-Transit' WHERE workspace_id = v_workspace AND shipment_id='SH004';
    UPDATE shipment SET status='Completed' WHERE workspace_id = v_workspace AND shipment_id='SH004';
    SELECT 'E1: shipment status' AS test,
           IF(status='Completed','PASS','FAIL') AS result
    FROM shipment WHERE workspace_id = v_workspace AND shipment_id='SH004';
    SELECT 'E2: source P002=31' AS test,
           IF(quantity_on_hand=31,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W003' AND product_id='P002';
    SELECT 'E3: destination P002=59' AS test,
           IF(quantity_on_hand=59,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P002';
    SELECT 'E4: source P008=54' AS test,
           IF(quantity_on_hand=54,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W003' AND product_id='P008';
    SELECT 'E5: destination P008=56' AS test,
           IF(quantity_on_hand=56,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P008';
    ROLLBACK;

    START TRANSACTION;
    INSERT INTO shipment(workspace_id,shipment_id,tracking_number,source_warehouse_id,dest_warehouse_id,
                         dispatch_date,estimated_arrival,status) VALUES(v_workspace, 'SH997','G3-TRACK-997','W001','W002',NOW(),DATE_ADD(NOW(),INTERVAL 2 DAY),'Pending');
    INSERT INTO shipment_detail(workspace_id,shipment_id,product_id,shipped_quantity) VALUES(v_workspace, 'SH997','P006',3);
    UPDATE shipment SET status='In-Transit' WHERE workspace_id = v_workspace AND shipment_id='SH997';
    UPDATE shipment SET status='Completed' WHERE workspace_id = v_workspace AND shipment_id='SH997';
    SELECT 'F1: source=12' AS test, IF(quantity_on_hand=12,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W001' AND product_id='P006';
    SELECT 'F2: new destination=3' AS test, IF(quantity_on_hand=3,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W002' AND product_id='P006';
    ROLLBACK;

    START TRANSACTION;
    INSERT INTO shipment(workspace_id,shipment_id,tracking_number,source_warehouse_id,dest_warehouse_id,
                         dispatch_date,estimated_arrival,status) VALUES(v_workspace, 'SH998','G3-TRACK-998','W004','W002',NOW(),DATE_ADD(NOW(),INTERVAL 2 DAY),'Pending');
    INSERT INTO shipment_detail(workspace_id,shipment_id,product_id,shipped_quantity) VALUES(v_workspace, 'SH998','P001',8);
    UPDATE shipment SET status='In-Transit' WHERE workspace_id = v_workspace AND shipment_id='SH998';
    UPDATE shipment SET status='Completed' WHERE workspace_id = v_workspace AND shipment_id='SH998';
    SELECT 'G1: source P001=3' AS test, IF(quantity_on_hand=3,'PASS','FAIL') AS result
    FROM inventory WHERE workspace_id = v_workspace AND warehouse_id='W004' AND product_id='P001';
    SELECT 'G2: low-stock alert' AS test, IF(COUNT(*)=1,'PASS','FAIL') AS result
    FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id='W004' AND product_id='P001' AND status='Pending';
    ROLLBACK;

    WITH RECURSIVE bom AS (
      SELECT parent_product_id,child_component_id,1 AS depth
      FROM product_structure WHERE workspace_id = v_workspace AND parent_product_id='P001'
      UNION ALL
      SELECT ps.parent_product_id,ps.child_component_id,b.depth+1
      FROM product_structure ps JOIN bom b ON ps.parent_product_id=b.child_component_id
      WHERE ps.workspace_id = v_workspace AND b.depth<20
    )
    SELECT 'H: multilevel BOM exists' AS test,
           IF(COALESCE(MAX(depth),0)>=2,'PASS','FAIL') AS result FROM bom;

    START TRANSACTION;

    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        INSERT INTO product_structure(workspace_id,parent_product_id,child_component_id,quantity_required) VALUES (v_workspace,'P010','P001',1);
    END;
    SELECT 'I1: indirect BOM cycle rejected' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        UPDATE supplier_order SET total_amount = 1 WHERE workspace_id = v_workspace AND order_id = 'O002';
    END;
    SELECT 'I2: invalid order total rejected' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    INSERT INTO supplier_order(workspace_id,order_id, supplier_id, order_date) VALUES(v_workspace, 'OT999', 'S001', CURRENT_DATE());
    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        UPDATE supplier_order SET status = 'Completed' WHERE workspace_id = v_workspace AND order_id = 'OT999';
    END;
    SELECT 'I3: empty order cannot complete' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        UPDATE shipment SET status = 'Completed' WHERE workspace_id = v_workspace AND shipment_id = 'SH004';
    END;
    SELECT 'I4: Pending cannot skip In-Transit' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    INSERT INTO shipment(workspace_id,shipment_id,tracking_number,source_warehouse_id,dest_warehouse_id,
                         dispatch_date,estimated_arrival) VALUES(v_workspace, 'SH999','G3-TRACK-999','W004','W002',NOW(),DATE_ADD(NOW(),INTERVAL 2 DAY));
    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        UPDATE shipment SET status = 'In-Transit' WHERE workspace_id = v_workspace AND shipment_id = 'SH999';
    END;
    SELECT 'I5: empty shipment cannot dispatch' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    INSERT INTO shipment_detail(workspace_id,shipment_id,product_id,shipped_quantity) VALUES (v_workspace,'SH999','P001',2), (v_workspace,'SH999','P005',10);
    UPDATE shipment SET status = 'In-Transit' WHERE workspace_id = v_workspace AND shipment_id = 'SH999';
    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        DELETE FROM shipment_detail WHERE workspace_id = v_workspace AND shipment_id = 'SH999' AND product_id = 'P001';
    END;
    SELECT 'I6: dispatched shipment lines are frozen' AS test, IF(v_rejected,'PASS','FAIL') AS result;

    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR SQLSTATE '45000' SET v_rejected = TRUE;
        UPDATE shipment SET status = 'Completed' WHERE workspace_id = v_workspace AND shipment_id = 'SH999';
    END;
    SELECT 'I7: partial shortage rolls back the transfer' AS test,
           IF(v_rejected
              AND (SELECT status FROM shipment WHERE workspace_id = v_workspace AND shipment_id = 'SH999') = 'In-Transit'
              AND (SELECT quantity_on_hand FROM inventory WHERE workspace_id = v_workspace AND warehouse_id = 'W004' AND product_id = 'P001') = 11
              AND (SELECT quantity_on_hand FROM inventory WHERE workspace_id = v_workspace AND warehouse_id = 'W004' AND product_id = 'P005') = 5
              AND (SELECT quantity_on_hand FROM inventory WHERE workspace_id = v_workspace AND warehouse_id = 'W002' AND product_id = 'P001') = 18
              AND NOT EXISTS (SELECT 1 FROM restock_alert WHERE workspace_id = v_workspace AND warehouse_id = 'W004' AND product_id = 'P001'),
              'PASS','FAIL') AS result;
    ROLLBACK;

    START TRANSACTION;
    INSERT INTO workspace(name) VALUES ('G3 SQL isolation test');
    SET v_other = LAST_INSERT_ID();
    INSERT INTO warehouse(workspace_id, warehouse_id, warehouse_name, location_address, capacity)
    VALUES(v_other, 'W001', 'Other destination', 'Test location', 100),
          (v_other, 'W003', 'Other source', 'Test location', 100);
    INSERT INTO product(workspace_id, product_id, product_name, unit, min_reorder_level, unit_price)
    VALUES(v_other, 'P002', 'Other product', 'piece', 0, 10);
    INSERT INTO inventory(workspace_id, warehouse_id, product_id, quantity_on_hand)
    VALUES(v_other, 'W003', 'P002', 2);
    INSERT INTO shipment(workspace_id, shipment_id, tracking_number, source_warehouse_id, dest_warehouse_id, dispatch_date, estimated_arrival)
    VALUES(v_other, 'SH004', 'Isolation-SH004', 'W003', 'W001', NOW(), NOW());
    INSERT INTO shipment_detail(workspace_id, shipment_id, product_id, shipped_quantity)
    VALUES(v_other, 'SH004', 'P002', 1);
    UPDATE shipment SET status = 'In-Transit' WHERE workspace_id = v_workspace AND shipment_id = 'SH004';
    UPDATE shipment SET status = 'Completed' WHERE workspace_id = v_workspace AND shipment_id = 'SH004';
    SELECT 'J1: same IDs do not affect another workspace' AS test,
           IF((SELECT quantity_on_hand FROM inventory WHERE workspace_id = v_other AND warehouse_id = 'W003' AND product_id = 'P002') = 2
              AND (SELECT status FROM shipment WHERE workspace_id = v_other AND shipment_id = 'SH004') = 'Pending'
              AND NOT EXISTS (SELECT 1 FROM inventory WHERE workspace_id = v_other AND warehouse_id = 'W001' AND product_id = 'P002'),
              'PASS', 'FAIL') AS result;
    SET v_rejected = FALSE;
    BEGIN
        DECLARE CONTINUE HANDLER FOR 1452 SET v_rejected = TRUE;
        INSERT INTO inventory(workspace_id, warehouse_id, product_id, quantity_on_hand)
        VALUES(v_other, 'W004', 'P002', 1);
    END;
    SELECT 'J2: foreign key cannot reference another workspace' AS test, IF(v_rejected, 'PASS', 'FAIL') AS result;
    ROLLBACK;
END$$
DELIMITER ;

CALL g3_workspace_trigger_suite();
DROP PROCEDURE g3_workspace_trigger_suite;
SET @g3_allow_test_writes = NULL;
