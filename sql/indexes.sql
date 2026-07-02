CREATE INDEX idx_indodax_pair_created_at
ON indodax_tickers (pair, created_at);

CREATE INDEX idx_indodax_created_at
ON indodax_tickers (created_at);

CREATE INDEX idx_indodax_pair
ON indodax_tickers (pair);

CREATE INDEX idx_indodax_created_id
ON indodax_tickers (created_at, id);