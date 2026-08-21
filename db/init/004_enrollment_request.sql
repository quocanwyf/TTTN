CREATE TABLE enrollment_request (
    request_id BIGSERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    user_code VARCHAR(30) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    role VARCHAR(20) NOT NULL DEFAULT 'resident' CHECK (role IN ('resident', 'staff', 'contractor')),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    notes VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE enrollment_request_image (
    image_id BIGSERIAL PRIMARY KEY,
    request_id BIGINT NOT NULL REFERENCES enrollment_request(request_id) ON DELETE CASCADE,
    image_path VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);
