-- MISPA 2025 Gold Layer Schema
-- Business-ready analytics tables

-- Gold: Unified Product Dimension (with WooCommerce reconciliation)
CREATE TABLE IF NOT EXISTS dim_productos_unificada (
    variant_id BIGINT PRIMARY KEY,
    sku TEXT UNIQUE NOT NULL,

    -- From Bsale (source of truth)
    producto_id BIGINT,
    nombre_bsale TEXT,
    descripcion_bsale TEXT,
    tipo_producto_id BIGINT,
    tipo_producto_nombre TEXT,
    codigo_barra TEXT,
    stock_ilimitado BOOLEAN,
    permite_stock_negativo BOOLEAN,

    -- From WooCommerce (commercial naming)
    nombre_web TEXT,
    categoria_web TEXT,
    subcategoria_web TEXT,
    marca_web TEXT,
    descripcion_web TEXT,

    -- Brand identification
    brand_id TEXT CHECK (brand_id IN ('bluefishing', 'epicbike', 'unknown')),

    -- Reconciliation status
    reconciled BOOLEAN DEFAULT FALSE,
    reconciliation_date TIMESTAMPTZ,

    -- Current state
    estado INT,

    -- Metadata
    batch_id UUID NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_dim_productos_sku ON dim_productos_unificada(sku);
CREATE INDEX idx_dim_productos_brand ON dim_productos_unificada(brand_id);
CREATE INDEX idx_dim_productos_reconciled ON dim_productos_unificada(reconciled);
CREATE INDEX idx_dim_productos_tipo ON dim_productos_unificada(tipo_producto_id);

-- Gold: Fact Sales Table
CREATE TABLE IF NOT EXISTS fact_ventas (
    id BIGSERIAL PRIMARY KEY,

    -- Keys
    documento_id BIGINT NOT NULL,
    variante_id BIGINT NOT NULL,
    cliente_id BIGINT,
    oficina_id BIGINT,

    -- Dimensions (denormalized for performance)
    sku TEXT,
    producto_nombre TEXT,
    cliente_nombre TEXT,
    oficina_nombre TEXT,
    brand_id TEXT,

    -- Date dimensions
    fecha_emision DATE NOT NULL,
    año INT GENERATED ALWAYS AS (EXTRACT(YEAR FROM fecha_emision)) STORED,
    mes INT GENERATED ALWAYS AS (EXTRACT(MONTH FROM fecha_emision)) STORED,
    trimestre INT GENERATED ALWAYS AS (EXTRACT(QUARTER FROM fecha_emision)) STORED,
    dia_semana INT GENERATED ALWAYS AS (EXTRACT(DOW FROM fecha_emision)) STORED,

    -- Metrics
    cantidad DECIMAL(15,3) NOT NULL,
    valor_unitario_neto DECIMAL(15,2),
    monto_neto DECIMAL(15,2),
    monto_total DECIMAL(15,2),
    descuento_total DECIMAL(15,2),
    monto_impuesto DECIMAL(15,2),

    -- Metadata
    batch_id UUID NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_fact_ventas_fecha ON fact_ventas(fecha_emision DESC);
CREATE INDEX idx_fact_ventas_variante ON fact_ventas(variante_id);
CREATE INDEX idx_fact_ventas_sku ON fact_ventas(sku);
CREATE INDEX idx_fact_ventas_cliente ON fact_ventas(cliente_id);
CREATE INDEX idx_fact_ventas_brand ON fact_ventas(brand_id);
CREATE INDEX idx_fact_ventas_año_mes ON fact_ventas(año, mes);

-- Gold: Fact Stock (current stock levels)
CREATE TABLE IF NOT EXISTS fact_stock (
    variante_id BIGINT NOT NULL,
    oficina_id BIGINT NOT NULL,

    -- Dimensions
    sku TEXT,
    producto_nombre TEXT,
    oficina_nombre TEXT,
    brand_id TEXT,

    -- Metrics
    cantidad_disponible DECIMAL(15,3),
    cantidad_reservada DECIMAL(15,3),
    cantidad_no_reservada DECIMAL(15,3),

    -- Metadata
    batch_id UUID NOT NULL,
    fecha_actualizacion TIMESTAMPTZ DEFAULT NOW(),

    PRIMARY KEY (variante_id, oficina_id)
);

CREATE INDEX idx_fact_stock_sku ON fact_stock(sku);
CREATE INDEX idx_fact_stock_brand ON fact_stock(brand_id);

-- Gold: Dimension Clients
CREATE TABLE IF NOT EXISTS dim_clientes (
    id BIGINT PRIMARY KEY,
    nombre TEXT,
    apellido TEXT,
    nombre_completo TEXT GENERATED ALWAYS AS (
        TRIM(CONCAT(nombre, ' ', apellido))
    ) STORED,
    empresa TEXT,
    email TEXT,
    telefono TEXT,
    ciudad TEXT,
    comuna TEXT,
    tipo TEXT,  -- 'empresa' or 'persona'
    estado INT,
    batch_id UUID NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_dim_clientes_email ON dim_clientes(email);
CREATE INDEX idx_dim_clientes_ciudad ON dim_clientes(ciudad);

-- Gold: Dimension Offices
CREATE TABLE IF NOT EXISTS dim_oficinas (
    id BIGINT PRIMARY KEY,
    nombre TEXT,
    descripcion TEXT,
    es_virtual BOOLEAN,
    estado INT,
    batch_id UUID NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Analytical Views

-- View: Sales by Brand
CREATE OR REPLACE VIEW ventas_por_marca AS
SELECT
    brand_id,
    fecha_emision,
    año,
    mes,
    COUNT(DISTINCT documento_id) as num_ventas,
    SUM(cantidad) as cantidad_total,
    SUM(monto_neto) as monto_neto_total,
    SUM(monto_total) as monto_total_total,
    AVG(valor_unitario_neto) as precio_promedio
FROM fact_ventas
GROUP BY brand_id, fecha_emision, año, mes;

-- View: Sales by Month
CREATE OR REPLACE VIEW ventas_por_mes AS
SELECT
    año,
    mes,
    brand_id,
    COUNT(DISTINCT documento_id) as num_ventas,
    SUM(cantidad) as cantidad_total,
    SUM(monto_total) as monto_total,
    COUNT(DISTINCT cliente_id) as clientes_unicos,
    COUNT(DISTINCT variante_id) as productos_unicos
FROM fact_ventas
GROUP BY año, mes, brand_id
ORDER BY año DESC, mes DESC;

-- View: Top Products
CREATE OR REPLACE VIEW top_productos AS
SELECT
    v.variante_id,
    v.sku,
    v.producto_nombre,
    v.brand_id,
    COUNT(DISTINCT v.documento_id) as num_ventas,
    SUM(v.cantidad) as cantidad_total,
    SUM(v.monto_total) as monto_total,
    AVG(v.valor_unitario_neto) as precio_promedio,
    MAX(v.fecha_emision) as ultima_venta
FROM fact_ventas v
GROUP BY v.variante_id, v.sku, v.producto_nombre, v.brand_id
ORDER BY monto_total DESC;

-- View: Stock by Brand
CREATE OR REPLACE VIEW stock_por_marca AS
SELECT
    brand_id,
    COUNT(DISTINCT variante_id) as num_productos,
    SUM(cantidad_disponible) as stock_total_disponible,
    SUM(cantidad_reservada) as stock_total_reservado,
    AVG(cantidad_disponible) as stock_promedio
FROM fact_stock
GROUP BY brand_id;

-- View: Client Ranking
CREATE OR REPLACE VIEW ranking_clientes AS
SELECT
    c.id,
    c.nombre_completo,
    c.email,
    c.ciudad,
    COUNT(DISTINCT v.documento_id) as num_compras,
    SUM(v.monto_total) as monto_total,
    AVG(v.monto_total) as ticket_promedio,
    MAX(v.fecha_emision) as ultima_compra
FROM dim_clientes c
LEFT JOIN fact_ventas v ON c.id = v.cliente_id
GROUP BY c.id, c.nombre_completo, c.email, c.ciudad
ORDER BY monto_total DESC;

-- View: Sales Trends (last 12 months)
CREATE OR REPLACE VIEW tendencia_ventas_12m AS
WITH monthly_sales AS (
    SELECT
        año,
        mes,
        brand_id,
        SUM(monto_total) as monto_total
    FROM fact_ventas
    WHERE fecha_emision >= CURRENT_DATE - INTERVAL '12 months'
    GROUP BY año, mes, brand_id
)
SELECT
    año,
    mes,
    TO_DATE(año || '-' || LPAD(mes::TEXT, 2, '0') || '-01', 'YYYY-MM-DD') as periodo,
    brand_id,
    monto_total,
    LAG(monto_total) OVER (PARTITION BY brand_id ORDER BY año, mes) as monto_mes_anterior,
    ROUND(
        ((monto_total - LAG(monto_total) OVER (PARTITION BY brand_id ORDER BY año, mes)) /
        NULLIF(LAG(monto_total) OVER (PARTITION BY brand_id ORDER BY año, mes), 0) * 100)::numeric,
        2
    ) as variacion_porcentual
FROM monthly_sales
ORDER BY año DESC, mes DESC, brand_id;

-- Comments
COMMENT ON TABLE dim_productos_unificada IS 'Unified product dimension with Bsale + WooCommerce data';
COMMENT ON COLUMN dim_productos_unificada.sku IS 'Reconciliation key between Bsale and WooCommerce';
COMMENT ON COLUMN dim_productos_unificada.brand_id IS 'Brand: bluefishing, epicbike, or unknown';
COMMENT ON TABLE fact_ventas IS 'Sales fact table (grain: document line item)';
COMMENT ON TABLE fact_stock IS 'Current stock levels by variant and office';

-- Function to refresh Gold layer
CREATE OR REPLACE FUNCTION refresh_gold_layer()
RETURNS void AS $$
BEGIN
    -- This will be populated by transformation scripts
    RAISE NOTICE 'Gold layer refresh triggered';
END;
$$ LANGUAGE plpgsql;
