ALTER TABLE access_log ALTER COLUMN user_id DROP NOT NULL;
ALTER TABLE access_log ADD COLUMN visitor_id BIGINT REFERENCES visitor(visitor_id);
ALTER TABLE access_log ADD CONSTRAINT chk_accesslog_subject CHECK (
    (user_id IS NOT NULL AND visitor_id IS NULL) OR 
    (user_id IS NULL AND visitor_id IS NOT NULL)
);

CREATE INDEX ix_accesslog_visitor_time ON access_log (visitor_id, event_time DESC);
