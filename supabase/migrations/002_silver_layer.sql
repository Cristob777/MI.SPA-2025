-- MISPA 2025 Silver Layer Schema
-- Cleaned, deduplicated, and normalized data

-- Silver: Products (latest version from most recent batch)
CREATE TABLE IF NOT EXISTS silver_products (
    id BIGINT PRIMARY KEY,
    nombre TEXT,
    descripcion TEXT,
    clasificacion INT,
    tipo_producto_id BIGINT,
    tipo_producto_nombre TEXT,  -- Denormalized for performance
    control_stock BOOLEAN,
    permite_decimal BOOLEAN,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_products_tipo ON silver_products(tipo_producto_id);
CREATE INDEX idx_silver_products_batch_id ON silver_products(batch_id);

-- Silver: Variants (cleaned, with product info)
CREATE TABLE IF NOT EXISTS silver_variants (
    id BIGINT PRIMARY KEY,
    sku TEXT UNIQUE NOT NULL,  -- Enforced uniqueness
    descripcion TEXT,
    codigo_barra TEXT,
    producto_id BIGINT NOT NULL,
    producto_nombre TEXT,  -- Denormalized
    tipo_producto_id BIGINT,  -- Denormalized
    stock_ilimitado BOOLEAN,
    permite_stock_negativo BOOLEAN,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_variants_sku ON silver_variants(sku);
CREATE INDEX idx_silver_variants_producto_id ON silver_variants(producto_id);
CREATE INDEX idx_silver_variants_batch_id ON silver_variants(batch_id);

-- Silver: Clients (cleaned)
CREATE TABLE IF NOT EXISTS silver_clients (
    id BIGINT PRIMARY KEY,
    nombre TEXT,
    apellido TEXT,
    codigo TEXT,
    empresa TEXT,
    email TEXT,
    telefono TEXT,
    ciudad TEXT,
    comuna TEXT,
    direccion TEXT,
    empresa_o_persona INT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_clients_email ON silver_clients(email);
CREATE INDEX idx_silver_clients_batch_id ON silver_clients(batch_id);

-- Silver: Offices
CREATE TABLE IF NOT EXISTS silver_offices (
    id BIGINT PRIMARY KEY,
    nombre TEXT,
    descripcion TEXT,
    es_virtual BOOLEAN,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_offices_batch_id ON silver_offices(batch_id);

-- Silver: Documents (cleaned sales)
CREATE TABLE IF NOT EXISTS silver_documents (
    id BIGINT PRIMARY KEY,
    numero INT,
    fecha_emision DATE NOT NULL,
    tipo_documento_id BIGINT,
    cliente_id BIGINT,
    cliente_nombre TEXT,  -- Denormalized
    oficina_id BIGINT,
    oficina_nombre TEXT,  -- Denormalized
    monto_total DECIMAL(15,2),
    monto_neto DECIMAL(15,2),
    monto_impuesto DECIMAL(15,2),
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_documents_fecha_emision ON silver_documents(fecha_emision);
CREATE INDEX idx_silver_documents_cliente_id ON silver_documents(cliente_id);
CREATE INDEX idx_silver_documents_oficina_id ON silver_documents(oficina_id);
CREATE INDEX idx_silver_documents_batch_id ON silver_documents(batch_id);

-- Silver: Document Details (cleaned line items)
CREATE TABLE IF NOT EXISTS silver_document_details (
    id BIGINT PRIMARY KEY,
    documento_id BIGINT NOT NULL,
    variante_id BIGINT NOT NULL,
    sku TEXT,  -- Denormalized for joins
    producto_nombre TEXT,  -- Denormalized
    cantidad DECIMAL(15,3) NOT NULL,
    valor_unitario_neto DECIMAL(15,2),
    monto_neto DECIMAL(15,2),
    monto_total DECIMAL(15,2),
    descuento_total DECIMAL(15,2),
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_silver_document_details_documento_id ON silver_document_details(documento_id);
CREATE INDEX idx_silver_document_details_variante_id ON silver_document_details(variante_id);
CREATE INDEX idx_silver_document_details_sku ON silver_document_details(sku);
CREATE INDEX idx_silver_document_details_batch_id ON silver_document_details(batch_id);

-- Silver: Stocks (aggregated by variant)
CREATE TABLE IF NOT EXISTS silver_stocks (
    variante_id BIGINT NOT NULL,
    oficina_id BIGINT NOT NULL,
    sku TEXT,  -- Denormalized
    oficina_nombre TEXT,  -- Denormalized
    cantidad_disponible DECIMAL(15,3),
    cantidad_reservada DECIMAL(15,3),
    cantidad_no_reservada DECIMAL(15,3),
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (variante_id, oficina_id)
);

CREATE INDEX idx_silver_stocks_variante_id ON silver_stocks(variante_id);
CREATE INDEX idx_silver_stocks_sku ON silver_stocks(sku);
CREATE INDEX idx_silver_stocks_batch_id ON silver_stocks(batch_id);

-- View: Stock totals by variant
CREATE OR REPLACE VIEW silver_stock_totals AS
SELECT
    variante_id,
    sku,
    SUM(cantidad_disponible) as total_disponible,
    SUM(cantidad_reservada) as total_reservada,
    SUM(cantidad_no_reservada) as total_no_reservada,
    COUNT(*) as num_oficinas
FROM silver_stocks
GROUP BY variante_id, sku;

COMMENT ON TABLE silver_products IS 'Cleaned products (latest version from most recent batch)';
COMMENT ON TABLE silver_variants IS 'Cleaned variants with enforced SKU uniqueness';
COMMENT ON TABLE silver_stocks IS 'Aggregated stock by variant and office';
