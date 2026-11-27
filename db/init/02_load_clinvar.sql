-- ---------------------------------------------------------------------------
-- REAL DATA: 65,172 ClinVar variants across 2,328 genes.
-- Source: Kaggle dataset "Genetic Variant Classifications"
--   (https://www.kaggle.com/datasets/kevinarvai/clinvar-conflicting, licence CC0),
--   built from the ClinVar GRCh37 VCF downloaded on 2018-04-07.
-- data/clinvar_variants.csv is produced from that download by scripts/prepare_clinvar.py.
-- Runs once, the first time the database volume is created.
-- ---------------------------------------------------------------------------

CREATE TEMP TABLE staging (
    symbol                TEXT,
    chrom                 TEXT,
    pos                   INTEGER,
    ref                   TEXT,
    alt                   TEXT,
    variant_type          TEXT,
    consequence           TEXT,
    clinical_significance TEXT
);

COPY staging FROM '/docker-entrypoint-initdb.d/data/clinvar_variants.csv' WITH (FORMAT csv, HEADER true);

-- One gene row per symbol (each gene sits on a single chromosome in this data).
INSERT INTO genes (symbol, chromosome)
SELECT symbol, min(chrom)
FROM staging
GROUP BY symbol
ORDER BY symbol;

INSERT INTO variants (gene_id, chrom, pos, ref, alt, variant_type, consequence, clinical_significance)
SELECT g.gene_id, s.chrom, s.pos, s.ref, s.alt, s.variant_type, NULLIF(s.consequence, ''), s.clinical_significance
FROM staging AS s
JOIN genes AS g ON g.symbol = s.symbol;

ANALYZE genes;
ANALYZE variants;
