-- Apply once to an existing supply_chain_g3 database after reviewing the preflight results.
USE supply_chain_g3;

SELECT LOWER(TRIM(supplier_name)) AS normalized_name, COUNT(*) AS total
FROM supplier
GROUP BY LOWER(TRIM(supplier_name))
HAVING COUNT(*) > 1;

SELECT supplier_id, supplier_name
FROM supplier
WHERE supplier_name IS NULL
   OR CHAR_LENGTH(TRIM(supplier_name)) = 0
   OR supplier_name <> TRIM(supplier_name);

ALTER TABLE supplier
    ADD CONSTRAINT chk_supplier_name_nonblank
        CHECK (CHAR_LENGTH(TRIM(supplier_name)) > 0 AND supplier_name = TRIM(supplier_name)),
    ADD CONSTRAINT uq_supplier_name UNIQUE (supplier_name);
