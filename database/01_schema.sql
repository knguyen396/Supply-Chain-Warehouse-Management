CREATE DATABASE IF NOT EXISTS supply_chain_g3_workspaces
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE supply_chain_g3_workspaces;

CREATE TABLE workspace (
    workspace_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL
) ENGINE = InnoDB;


CREATE TABLE warehouse (
    workspace_id BIGINT UNSIGNED NOT NULL,
    warehouse_id VARCHAR(10) NOT NULL,
    warehouse_name VARCHAR(100) NOT NULL,
    location_address TEXT NOT NULL,
    capacity INT NOT NULL,
    CONSTRAINT chk_warehouse_capacity CHECK (capacity > 0),
    PRIMARY KEY (workspace_id, warehouse_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE product (
    workspace_id BIGINT UNSIGNED NOT NULL,
    product_id VARCHAR(10) NOT NULL,
    product_name VARCHAR(100) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    min_reorder_level INT NOT NULL DEFAULT 0,
    unit_price DECIMAL(10, 2) NOT NULL,
    CONSTRAINT chk_product_reorder CHECK (min_reorder_level >= 0),
    CONSTRAINT chk_product_price CHECK (unit_price >= 0),
    PRIMARY KEY (workspace_id, product_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE supplier (
    workspace_id BIGINT UNSIGNED NOT NULL,
    supplier_id VARCHAR(10) NOT NULL,
    supplier_name VARCHAR(100) NOT NULL,
    contact_email VARCHAR(100) NOT NULL,
    phone_number VARCHAR(11) NOT NULL,
    address VARCHAR(100) NOT NULL,
    CONSTRAINT chk_supplier_email CHECK (
        contact_email NOT REGEXP '[[:space:]]'
        AND contact_email REGEXP '^[^@]+@[^@]+[.][^@]+$'
    ),
    CONSTRAINT chk_supplier_address CHECK (
        CHAR_LENGTH(TRIM(address)) > 0
        AND address REGEXP '[[:alnum:]]'
        AND address NOT REGEXP '[^[:alnum:] ,./#-]'
    ),
    CONSTRAINT chk_supplier_phone_number CHECK (phone_number REGEXP '^[0-9]{11}$'),
    CONSTRAINT uq_supplier_phone_number UNIQUE (workspace_id, phone_number),
    CONSTRAINT chk_supplier_name_nonblank CHECK (CHAR_LENGTH(TRIM(supplier_name)) > 0 AND supplier_name = TRIM(supplier_name)),
    CONSTRAINT uq_supplier_name UNIQUE (workspace_id, supplier_name),
    PRIMARY KEY (workspace_id, supplier_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE supplier_order (
    workspace_id BIGINT UNSIGNED NOT NULL,
    order_id VARCHAR(10) NOT NULL,
    supplier_id VARCHAR(10) NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    total_amount DECIMAL(12, 2) NOT NULL DEFAULT 0,
    INDEX idx_order_supplier_status (supplier_id, status),
    CONSTRAINT fk_order_supplier FOREIGN KEY (workspace_id, supplier_id)
        REFERENCES supplier (workspace_id, supplier_id),
    CONSTRAINT chk_order_status CHECK (status IN ('Pending', 'Completed', 'Canceled')),
    CONSTRAINT chk_order_amount CHECK (total_amount >= 0),
    PRIMARY KEY (workspace_id, order_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE shipment (
    workspace_id BIGINT UNSIGNED NOT NULL,
    shipment_id VARCHAR(10) NOT NULL,
    tracking_number VARCHAR(50) NOT NULL,
    source_warehouse_id VARCHAR(10) NOT NULL,
    dest_warehouse_id VARCHAR(10) NOT NULL,
    dispatch_date DATETIME NOT NULL,
    estimated_arrival DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    INDEX idx_shipment_source_status (source_warehouse_id, status),
    CONSTRAINT fk_shipment_source FOREIGN KEY (workspace_id, source_warehouse_id)
        REFERENCES warehouse (workspace_id, warehouse_id),
    CONSTRAINT fk_shipment_dest FOREIGN KEY (workspace_id, dest_warehouse_id)
        REFERENCES warehouse (workspace_id, warehouse_id),
    CONSTRAINT chk_shipment_warehouses CHECK (source_warehouse_id <> dest_warehouse_id),
    CONSTRAINT chk_shipment_dates CHECK (estimated_arrival >= dispatch_date),
    CONSTRAINT chk_shipment_status CHECK (status IN ('Pending', 'In-Transit', 'Completed', 'Canceled')),
    PRIMARY KEY (workspace_id, shipment_id),
    UNIQUE (workspace_id, tracking_number),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE inventory (
    workspace_id BIGINT UNSIGNED NOT NULL,
    warehouse_id VARCHAR(10) NOT NULL,
    product_id VARCHAR(10) NOT NULL,
    quantity_on_hand INT NOT NULL DEFAULT 0,
    last_updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventory_warehouse FOREIGN KEY (workspace_id, warehouse_id)
        REFERENCES warehouse (workspace_id, warehouse_id),
    CONSTRAINT fk_inventory_product FOREIGN KEY (workspace_id, product_id)
        REFERENCES product (workspace_id, product_id),
    CONSTRAINT chk_inventory_quantity CHECK (quantity_on_hand >= 0),
    PRIMARY KEY (workspace_id, warehouse_id, product_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE product_structure (
    workspace_id BIGINT UNSIGNED NOT NULL,
    parent_product_id VARCHAR(10) NOT NULL,
    child_component_id VARCHAR(10) NOT NULL,
    quantity_required INT NOT NULL,
    CONSTRAINT fk_bom_parent FOREIGN KEY (workspace_id, parent_product_id)
        REFERENCES product (workspace_id, product_id),
    CONSTRAINT fk_bom_child FOREIGN KEY (workspace_id, child_component_id)
        REFERENCES product (workspace_id, product_id),
    CONSTRAINT chk_bom_quantity CHECK (quantity_required > 0),
    CONSTRAINT chk_bom_no_self CHECK (parent_product_id <> child_component_id),
    PRIMARY KEY (workspace_id, parent_product_id, child_component_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE supplier_order_detail (
    workspace_id BIGINT UNSIGNED NOT NULL,
    order_id VARCHAR(10) NOT NULL,
    product_id VARCHAR(10) NOT NULL,
    order_quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    CONSTRAINT fk_order_detail_order FOREIGN KEY (workspace_id, order_id)
        REFERENCES supplier_order (workspace_id, order_id),
    CONSTRAINT fk_order_detail_product FOREIGN KEY (workspace_id, product_id)
        REFERENCES product (workspace_id, product_id),
    CONSTRAINT chk_order_detail_quantity CHECK (order_quantity BETWEEN 1 AND 10000),
    CONSTRAINT chk_order_detail_price CHECK (unit_price >= 0),
    PRIMARY KEY (workspace_id, order_id, product_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE shipment_detail (
    workspace_id BIGINT UNSIGNED NOT NULL,
    shipment_id VARCHAR(10) NOT NULL,
    product_id VARCHAR(10) NOT NULL,
    shipped_quantity INT NOT NULL,
    CONSTRAINT fk_shipment_detail_shipment FOREIGN KEY (workspace_id, shipment_id)
        REFERENCES shipment (workspace_id, shipment_id),
    CONSTRAINT fk_shipment_detail_product FOREIGN KEY (workspace_id, product_id)
        REFERENCES product (workspace_id, product_id),
    CONSTRAINT chk_shipped_quantity CHECK (shipped_quantity > 0),
    PRIMARY KEY (workspace_id, shipment_id, product_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;

CREATE TABLE restock_alert (
    workspace_id BIGINT UNSIGNED NOT NULL,
    alert_id VARCHAR(10) NOT NULL,
    warehouse_id VARCHAR(10) NOT NULL,
    product_id VARCHAR(10) NOT NULL,
    alert_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    INDEX idx_alert_inventory_status (warehouse_id, product_id, status),
    CONSTRAINT fk_alert_inventory FOREIGN KEY (workspace_id, warehouse_id, product_id)
        REFERENCES inventory (workspace_id, warehouse_id, product_id),
    CONSTRAINT chk_alert_status CHECK (status IN ('Pending', 'Resolved')),
    PRIMARY KEY (workspace_id, alert_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id)
) ENGINE = InnoDB;
