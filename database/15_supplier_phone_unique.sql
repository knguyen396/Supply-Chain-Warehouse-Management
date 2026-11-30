-- Apply once to an existing supply_chain_g3 database after reviewing the preflight results.
USE supply_chain_g3;

SELECT phone_number, COUNT(*) AS total
FROM supplier
GROUP BY phone_number
HAVING COUNT(*) > 1;

ALTER TABLE supplier
    ADD CONSTRAINT uq_supplier_phone_number UNIQUE (phone_number);
