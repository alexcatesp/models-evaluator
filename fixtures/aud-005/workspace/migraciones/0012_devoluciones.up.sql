CREATE TABLE devoluciones (
    id BIGSERIAL PRIMARY KEY,
    pedido_id BIGINT,
    importe NUMERIC(10, 2) NOT NULL,
    motivo TEXT,
    creada_en TIMESTAMPTZ NOT NULL DEFAULT now()
);
