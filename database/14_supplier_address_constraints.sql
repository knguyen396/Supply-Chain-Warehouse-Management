-- Apply once to an existing supply_chain_g3 database after reviewing the preflight results.
USE supply_chain_g3;

SELECT supplier_id, address
FROM supplier
WHERE address IS NULL
   OR CHAR_LENGTH(address) > 100
   OR CHAR_LENGTH(TRIM(address)) = 0
   OR address NOT REGEXP '[[:alnum:]]'
   OR address REGEXP '[^[:alnum:] ,./#-]';

ALTER TABLE supplier
    MODIFY address VARCHAR(100) NOT NULL,
    ADD CONSTRAINT chk_supplier_address CHECK (
        CHAR_LENGTH(TRIM(address)) > 0
        AND address REGEXP '[[:alnum:]]'
        AND address NOT REGEXP '[^[:alnum:] ,./#-]'
    );
