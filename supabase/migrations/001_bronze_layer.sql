-- MISPA 2025 Bronze Layer Schema
-- Raw data from Bsale API (append-only, immutable)

-- Extension for UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Extraction metadata table
CREATE TABLE IF NOT EXISTS extraction_metadata (
    id BIGSERIAL PRIMARY KEY,
    batch_id UUID NOT NULL UNIQUE,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    entities_extracted TEXT[] NOT NULL,
    total_records INT NOT NULL,
    duration_seconds FLOAT NOT NULL,
    success BOOLEAN NOT NULL,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_extraction_metadata_batch_id ON extraction_metadata(batch_id);
CREATE INDEX idx_extraction_metadata_timestamp ON extraction_metadata(extraction_timestamp DESC);

-- Bronze: Products (raw from Bsale)
CREATE TABLE IF NOT EXISTS bronze_products (
    id BIGINT NOT NULL,
    href TEXT,
    nombre TEXT,
    descripcion TEXT,
    clasificacion INT,
    cuenta_contable TEXT,
    centro_costo TEXT,
    permite_decimal BOOLEAN,
    control_stock BOOLEAN,
    imprimir_detalle BOOLEAN,
    prestashop_product_id INT,
    prestashop_attribute_id INT,
    tipo_producto_id BIGINT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_products_batch_id ON bronze_products(batch_id);
CREATE INDEX idx_bronze_products_tipo ON bronze_products(tipo_producto_id);

-- Bronze: Variants (contains SKU - reconciliation key)
CREATE TABLE IF NOT EXISTS bronze_variants (
    id BIGINT NOT NULL,
    href TEXT,
    sku TEXT,  -- THIS IS THE RECONCILIATION KEY
    descripcion TEXT,
    stock_ilimitado BOOLEAN,
    permite_stock_negativo BOOLEAN,
    codigo_barra TEXT,
    codigo_interno TEXT,
    atributo1_valor TEXT,
    atributo2_valor TEXT,
    atributo3_valor TEXT,
    producto_id BIGINT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_variants_batch_id ON bronze_variants(batch_id);
CREATE INDEX idx_bronze_variants_sku ON bronze_variants(sku);
CREATE INDEX idx_bronze_variants_producto_id ON bronze_variants(producto_id);

-- Bronze: Product Types (categories in Bsale)
CREATE TABLE IF NOT EXISTS bronze_product_types (
    id BIGINT NOT NULL,
    href TEXT,
    nombre TEXT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_product_types_batch_id ON bronze_product_types(batch_id);

-- Bronze: Clients
CREATE TABLE IF NOT EXISTS bronze_clients (
    id BIGINT NOT NULL,
    href TEXT,
    nombre TEXT,
    apellido TEXT,
    codigo TEXT,
    empresa TEXT,
    nota TEXT,
    email TEXT,
    telefono TEXT,
    actividad TEXT,
    ciudad TEXT,
    comuna TEXT,
    direccion TEXT,
    empresa_o_persona INT,
    prestashop_client_id INT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_clients_batch_id ON bronze_clients(batch_id);
CREATE INDEX idx_bronze_clients_email ON bronze_clients(email);

-- Bronze: Offices
CREATE TABLE IF NOT EXISTS bronze_offices (
    id BIGINT NOT NULL,
    href TEXT,
    nombre TEXT,
    descripcion TEXT,
    direccion TEXT,
    telefono TEXT,
    celular TEXT,
    email TEXT,
    es_virtual BOOLEAN,
    centro_costo TEXT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_offices_batch_id ON bronze_offices(batch_id);

-- Bronze: Documents (invoices, sales)
CREATE TABLE IF NOT EXISTS bronze_documents (
    id BIGINT NOT NULL,
    href TEXT,
    numero INT,
    fecha_emision DATE,
    fecha_vencimiento DATE,
    fecha_generacion TIMESTAMPTZ,
    monto_total DECIMAL(15,2),
    monto_neto DECIMAL(15,2),
    monto_impuesto DECIMAL(15,2),
    monto_exento DECIMAL(15,2),
    monto_no_exento DECIMAL(15,2),
    url_vista_publica TEXT,
    url_pdf TEXT,
    url_vista_publica_original TEXT,
    url_pdf_original TEXT,
    ted TEXT,
    declarar_sii BOOLEAN,
    id_venta TEXT,
    informado_sii INT,
    respuesta_sii TEXT,
    tipo_documento_id BIGINT,
    oficina_id BIGINT,
    cliente_id BIGINT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_documents_batch_id ON bronze_documents(batch_id);
CREATE INDEX idx_bronze_documents_fecha_emision ON bronze_documents(fecha_emision);
CREATE INDEX idx_bronze_documents_cliente_id ON bronze_documents(cliente_id);
CREATE INDEX idx_bronze_documents_oficina_id ON bronze_documents(oficina_id);

-- Bronze: Document Details (line items)
CREATE TABLE IF NOT EXISTS bronze_document_details (
    id BIGINT NOT NULL,
    href TEXT,
    numero_linea INT,
    valor_unitario_neto DECIMAL(15,2),
    cantidad DECIMAL(15,3),
    monto_neto DECIMAL(15,2),
    monto_total DECIMAL(15,2),
    descuento_neto DECIMAL(15,2),
    descuento_total DECIMAL(15,2),
    monto_impuesto DECIMAL(15,2),
    comentario TEXT,
    variante_id BIGINT,
    documento_id BIGINT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_document_details_batch_id ON bronze_document_details(batch_id);
CREATE INDEX idx_bronze_document_details_documento_id ON bronze_document_details(documento_id);
CREATE INDEX idx_bronze_document_details_variante_id ON bronze_document_details(variante_id);

-- Bronze: Stocks
CREATE TABLE IF NOT EXISTS bronze_stocks (
    variante_id BIGINT NOT NULL,
    oficina_id BIGINT NOT NULL,
    cantidad_disponible DECIMAL(15,3),
    cantidad_reservada DECIMAL(15,3),
    cantidad_no_reservada DECIMAL(15,3),
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (variante_id, oficina_id, batch_id)
);

CREATE INDEX idx_bronze_stocks_batch_id ON bronze_stocks(batch_id);
CREATE INDEX idx_bronze_stocks_variante_id ON bronze_stocks(variante_id);

-- Bronze: Payments
CREATE TABLE IF NOT EXISTS bronze_payments (
    id BIGINT NOT NULL,
    href TEXT,
    fecha_registro TIMESTAMPTZ,
    monto DECIMAL(15,2),
    documento_id BIGINT,
    estado INT,
    batch_id UUID NOT NULL,
    extraction_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (id, batch_id)
);

CREATE INDEX idx_bronze_payments_batch_id ON bronze_payments(batch_id);
CREATE INDEX idx_bronze_payments_documento_id ON bronze_payments(documento_id);

-- Comments explaining the architecture
COMMENT ON TABLE extraction_metadata IS 'Metadata for each atomic extraction batch';
COMMENT ON TABLE bronze_products IS 'Raw products from Bsale API (append-only)';
COMMENT ON TABLE bronze_variants IS 'Raw variants from Bsale API - contains SKU for reconciliation';
COMMENT ON COLUMN bronze_variants.sku IS 'CRITICAL: Reconciliation key between Bsale and WooCommerce';
COMMENT ON TABLE bronze_stocks IS 'Raw stock data from Bsale API';
COMMENT ON TABLE bronze_documents IS 'Raw sales documents (invoices, tickets) from Bsale API';
