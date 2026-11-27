-- Schema for the variant-count pipeline.
-- genes: one row per gene (HGNC symbol + GRCh38 location).
-- variants: one row per observed variant, linked to its gene by gene_id.

CREATE TABLE genes (
    gene_id     SERIAL PRIMARY KEY,
    symbol      TEXT    NOT NULL UNIQUE,      -- HGNC gene symbol, e.g. TP53
    full_name   TEXT,
    chromosome  TEXT    NOT NULL,             -- UCSC style, e.g. chr17
    start_pos   INTEGER,                      -- GRCh38, 1-based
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
                          CHECK (variant_type IN ('SNV', 'insertion', 'deletion')),
    consequence           TEXT,               -- missense, nonsense, frameshift, ...
    clinical_significance TEXT                -- pathogenic, benign, ...
);

-- The pipeline joins and groups on gene_id.
CREATE INDEX variants_gene_id_idx ON variants (gene_id);
