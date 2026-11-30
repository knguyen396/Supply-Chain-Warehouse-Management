-- Apply once to an existing supply_chain_g3 database after reviewing the preflight results.
USE supply_chain_g3;

SELECT supplier_id, contact_email
FROM supplier
WHERE contact_email IS NULL
   OR contact_email = ''
   OR contact_email REGEXP '[[:space:]]'
   OR contact_email NOT REGEXP '^[^@]+@[^@]+[.][^@]+$';

ALTER TABLE supplier
    MODIFY contact_email VARCHAR(100) NOT NULL,
    ADD CONSTRAINT chk_supplier_email CHECK (
        contact_email NOT REGEXP '[[:space:]]'
        AND contact_email REGEXP '^[^@]+@[^@]+[.][^@]+$'
    );
