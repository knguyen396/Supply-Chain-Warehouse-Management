-- Apply after checking the preflight query. Fix any returned supplier phone values first.
USE supply_chain_g3;

SELECT supplier_id, phone_number
FROM supplier
WHERE phone_number IS NULL
   OR phone_number NOT REGEXP '^[0-9]{11}$';

ALTER TABLE supplier
    MODIFY phone_number VARCHAR(11) NOT NULL,
    ADD CONSTRAINT chk_supplier_phone_number
        CHECK (phone_number REGEXP '^[0-9]{11}$');
