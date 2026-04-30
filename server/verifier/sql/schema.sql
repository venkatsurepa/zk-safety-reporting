-- Posterior storage for the verifier.
-- One row per (cell_id, epoch, category); alpha is the running pseudo-count.

CREATE TABLE IF NOT EXISTS posteriors (
    cell_id BIGINT NOT NULL,
    epoch BIGINT NOT NULL,
    category INTEGER NOT NULL,
    alpha DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (cell_id, epoch, category)
);

CREATE INDEX IF NOT EXISTS idx_posteriors_cell_epoch
    ON posteriors (cell_id, epoch);
