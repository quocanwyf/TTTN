CREATE TABLE visitor (
    visitor_id   BIGSERIAL PRIMARY KEY,
    full_name    VARCHAR(100) NOT NULL,
    phone        VARCHAR(20),
    host_user_id BIGINT REFERENCES "user"(user_id),
    valid_from   TIMESTAMP NOT NULL DEFAULT now(),
    valid_until  TIMESTAMP NOT NULL,
    created_by   BIGINT NOT NULL REFERENCES admin(admin_id),
    created_at   TIMESTAMP NOT NULL DEFAULT now()
);

ALTER TABLE face_embedding ALTER COLUMN user_id DROP NOT NULL;
ALTER TABLE face_embedding ADD COLUMN visitor_id BIGINT REFERENCES visitor(visitor_id);
ALTER TABLE face_embedding ADD CONSTRAINT chk_embedding_subject CHECK (
    (user_id IS NOT NULL AND visitor_id IS NULL) OR 
    (user_id IS NULL AND visitor_id IS NOT NULL)
);

CREATE INDEX ix_face_embedding_visitor ON face_embedding (visitor_id);
