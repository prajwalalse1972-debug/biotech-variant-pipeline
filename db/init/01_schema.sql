-- Schema for the variant-count pipeline.
-- genes: one row per gene (HGNC symbol + chromosome).
-- variants: one row per ClinVar variant, linked to its gene by gene_id.
-- Positions are on GRCh37, the genome build of the ClinVar release the data comes from.

CREATE TABLE genes (
    gene_id     SERIAL PRIMARY KEY,
    symbol      TEXT    NOT NULL UNIQUE,      -- HGNC gene symbol, e.g. TP53
    full_name   TEXT,                         -- not in the current data (NULL)
    chromosome  TEXT    NOT NULL,             -- UCSC style, e.g. chr17
    start_pos   INTEGER,                      -- gene bounds, 1-based (NULL: not in the current data)
    end_pos     INTEGER,
    CHECK (start_pos IS NULL OR end_pos IS NULL OR start_pos <= end_pos)
);

CREATE TABLE variants (
    variant_id            SERIAL PRIMARY KEY,
    gene_id               INTEGER NOT NULL REFERENCES genes (gene_id),
    chrom                 TEXT    NOT NULL,
    pos                   INTEGER NOT NULL CHECK (pos > 0),
    ref                   TEXT    NOT NULL,   -- VCF-style reference allele
    alt                   TEXT    NOT NULL,   -- VCF-style alternate allele
    variant_type          TEXT    NOT NULL
                          CHECK (variant_type IN ('SNV', 'deletion', 'duplication', 'insertion',
                                                  'indel', 'inversion', 'microsatellite')),
    consequence           TEXT,               -- most severe Sequence Ontology term, e.g. missense_variant
    clinical_significance TEXT                -- do ClinVar submitters agree on the classification?
                          CHECK (clinical_significance IN ('consistent', 'conflicting'))
);

-- The pipeline joins and groups on gene_id.
CREATE INDEX variants_gene_id_idx ON variants (gene_id);
