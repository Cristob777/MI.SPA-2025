# MISPA 2025 - System Architecture

## Overview

MISPA 2025 is a Business Intelligence system that unifies transactional data from Bsale with product information from two e-commerce websites (BlueFishing.cl and EpicBike.cl).

## Critical Design Principle: Atomic Extraction

**Problem Solved**: Previous implementation failed with **82.6% orphan IDs** because entities were extracted at different times, causing foreign key mismatches.

**Solution**: All entities are extracted with the **same batch_id** and timestamp window, guaranteeing referential integrity.

```python
# Atomic extraction ensures all entities share the same batch_id
extracted_data, metadata = extractor.extract_atomic(validate=True)

# All records have consistent batch_id:
# - products: batch_id = "abc-123"
# - variants: batch_id = "abc-123"
# - stocks: batch_id = "abc-123"
# - documents: batch_id = "abc-123"
```

## Data Flow Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      BSALE API                              │
│              (Source of Truth)                              │
│  Products • Variants • Documents • Clients • Stocks         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ Atomic Extraction
                       │ (same batch_id)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   BRONZE LAYER                              │
│              Raw data (append-only)                         │
│  bronze_products • bronze_variants • bronze_stocks          │
│  bronze_documents • bronze_clients • bronze_offices         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ Transformation
                       │ (cleaning, deduplication, enrichment)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   SILVER LAYER                              │
│         Cleaned, normalized data                            │
│  silver_products • silver_variants • silver_stocks          │
│  silver_documents • silver_clients • silver_offices         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ Transformation + Reconciliation
                       │ (SKU matching with WooCommerce)
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    GOLD LAYER                               │
│              Business-ready analytics                       │
│                                                             │
│  Dimensions:                                                │
│  • dim_productos_unificada (Bsale + WooCommerce)           │
│  • dim_clientes                                             │
│  • dim_oficinas                                             │
│                                                             │
│  Facts:                                                     │
│  • fact_ventas (sales transactions)                         │
│  • fact_stock (current inventory)                           │
│                                                             │
│  Views:                                                     │
│  • ventas_por_mes • top_productos                           │
│  • ranking_clientes • tendencia_ventas_12m                  │
└─────────────────────────────────────────────────────────────┘
```

## Data Layers Explained

### Bronze Layer: Raw Data

**Purpose**: Immutable storage of raw API data

**Characteristics**:
- Append-only (never updated)
- Exact API structure preserved
- Field names converted: camelCase → snake_case
- Each record tagged with `batch_id` and `extraction_timestamp`
- Primary key: `(id, batch_id)` for most entities

**Tables**:
- `bronze_products`
- `bronze_variants` (contains SKU)
- `bronze_product_types`
- `bronze_documents`
- `bronze_document_details`
- `bronze_clients`
- `bronze_offices`
- `bronze_stocks`
- `bronze_payments`

**Example**:
```sql
SELECT * FROM bronze_variants WHERE batch_id = 'abc-123';

-- Results include raw API fields:
-- id, sku, descripcion, stock_ilimitado, producto_id, batch_id, extraction_timestamp
```

### Silver Layer: Cleaned Data

**Purpose**: Cleaned, deduplicated, and enriched data

**Characteristics**:
- Upsert (latest version wins)
- Referential integrity enforced
- Denormalized for performance (e.g., product name in variants)
- NULL values cleaned
- Invalid references filtered out

**Tables**:
- `silver_products`
- `silver_variants`
- `silver_clients`
- `silver_offices`
- `silver_documents`
- `silver_document_details`
- `silver_stocks`

**Transformations**:
1. Latest record by ID (deduplication)
2. Join with related entities for denormalization
3. Validate foreign key references
4. Clean NULL/invalid values

**Example**:
```sql
SELECT * FROM silver_variants WHERE sku = 'BF-JIG-001';

-- Includes denormalized product info:
-- id, sku, producto_nombre (from products), tipo_producto_id
```

### Gold Layer: Analytics-Ready

**Purpose**: Business-ready tables for reporting and analytics

**Characteristics**:
- Optimized for queries, not writes
- Heavily denormalized
- Dimension and fact tables (star schema)
- Analytical views for common queries
- Reconciled with WooCommerce data

**Tables**:

**Dimensions**:
- `dim_productos_unificada`: Products with Bsale + WooCommerce data
- `dim_clientes`: Customer dimension
- `dim_oficinas`: Office/warehouse dimension

**Facts**:
- `fact_ventas`: Sales transactions (grain: document line item)
- `fact_stock`: Current inventory levels

**Views**:
- `ventas_por_mes`: Monthly sales aggregation
- `ventas_por_marca`: Sales by brand
- `top_productos`: Best-selling products
- `ranking_clientes`: Customer ranking by revenue
- `tendencia_ventas_12m`: 12-month sales trend

**Example**:
```sql
-- Get top products for BlueFishing
SELECT * FROM top_productos
WHERE brand_id = 'bluefishing'
ORDER BY monto_total DESC
LIMIT 10;

-- Monthly sales trend
SELECT * FROM ventas_por_mes
WHERE brand_id = 'epicbike'
ORDER BY año DESC, mes DESC;
```

## Key Entities and Relationships

### Products Hierarchy

```
product (general item)
  ↓
variant (specific SKU)
  ↓
stock (inventory by office)
```

**Example**:
- Product: "Jig Bad Fish" (general)
- Variant: "Jig Bad Fish 20g Azul" (SKU: BF-JIG-001)
- Stock: Office 1 = 50 units, Office 2 = 30 units

### Sales Hierarchy

```
document (invoice/ticket)
  ↓
document_detail (line item)
  ↓
variant (product sold)
```

**Example**:
- Document: Invoice #12345
- Detail 1: 2x Jig Bad Fish 20g (SKU: BF-JIG-001) = $40
- Detail 2: 1x Caña Sakana (SKU: BF-ROD-100) = $150

### Reconciliation: Bsale ↔ WooCommerce

**Key**: `SKU` (stored as `variants.code` in Bsale)

**Process**:
1. Extract variants from Bsale (includes SKU)
2. Match with WooCommerce products by SKU
3. Combine data in `dim_productos_unificada`

**Fields from Bsale** (source of truth):
- `variant_id`, `sku`, `producto_id`
- Stock levels, pricing
- Product type/category

**Fields from WooCommerce** (commercial):
- `nombre_web`, `descripcion_web`
- `categoria_web`, `marca_web`
- `brand_id` (bluefishing or epicbike)

**Unmatched Products**:
- Still included in `dim_productos_unificada`
- `reconciled = false`
- `brand_id = 'unknown'`
- No web fields (NULL)

## Atomic Extraction Implementation

### Why It Matters

Non-atomic extraction causes:
- Orphan IDs (references to non-existent records)
- Inconsistent data snapshots
- Failed transformations
- Inaccurate analytics

### How It Works

```python
class BsaleExtractor:
    def extract_atomic(self, entities, validate=True):
        # 1. Generate single batch_id for entire extraction
        batch_id = str(uuid4())
        timestamp = datetime.utcnow().isoformat()

        # 2. Extract ALL entities with same batch_id
        for entity in entities:
            records = self._extract_entity(entity, batch_id, timestamp)
            all_records[entity] = records

        # 3. Validate referential integrity BEFORE loading
        if validate:
            self._validate_extraction(all_records)

        return all_records, metadata
```

### Validation Checks

Before loading to database:
1. **Variants → Products**: All variant.producto_id exist in products
2. **Stocks → Variants**: All stock.variante_id exist in variants
3. **Stocks → Offices**: All stock.oficina_id exist in offices
4. **Documents → Clients**: All document.cliente_id exist in clients

If any check fails, extraction is rejected.

## API Architecture

### FastAPI Backend

**Endpoints**:

| Endpoint | Purpose | Example |
|----------|---------|---------|
| `GET /api/v1/productos` | List products | `?brand_id=bluefishing` |
| `GET /api/v1/ventas` | List sales | `?fecha_desde=2024-01-01` |
| `GET /api/v1/stock` | Current stock | `?sku=BF-JIG-001` |
| `GET /api/v1/ventas/por-mes` | Monthly sales | Returns time series |
| `GET /api/v1/top-productos` | Best sellers | `?limit=10` |
| `GET /api/v1/batches/latest` | Latest extraction | Returns batch metadata |

**Response Format**:
```json
{
  "variant_id": 123,
  "sku": "BF-JIG-001",
  "nombre_web": "Jig Bad Fish 20g",
  "marca_web": "BADFISH",
  "brand_id": "bluefishing",
  "reconciled": true
}
```

## Database Schema Conventions

### Naming

- **SQL/Database**: `snake_case`
  - Tables: `bronze_variants`, `fact_ventas`
  - Columns: `producto_id`, `monto_total`

- **Python**: `snake_case`
  - Functions: `extract_atomic()`, `transform_products()`
  - Variables: `batch_id`, `extracted_data`

- **TypeScript/JS**: `camelCase` (future frontend)
  - Props: `productId`, `montoTotal`

### Field Mappings

Bsale API (camelCase) → Database (snake_case):

```python
"unlimitedStock" → "stock_ilimitado"
"netAmount" → "monto_neto"
"barCode" → "codigo_barra"
"product" → "producto_id"  # Extract ID from nested object
```

## Security Considerations

### API Access

- Use `SUPABASE_SERVICE_KEY` for ETL operations (bypass RLS)
- Use `SUPABASE_ANON_KEY` for read-only API access
- Configure Row Level Security (RLS) in production

### Credentials

- Never commit `.env` file
- Rotate API tokens regularly
- Use environment-specific credentials

### Data Privacy

- Client data (emails, phones) subject to GDPR/local privacy laws
- Implement data retention policies
- Anonymize in non-production environments

## Performance Optimizations

### Indexes

All critical indexes created by migrations:
- Foreign keys: `idx_bronze_variants_producto_id`
- Filters: `idx_fact_ventas_brand`
- Dates: `idx_fact_ventas_fecha`
- SKU lookups: `idx_silver_variants_sku`

### Denormalization

Gold layer heavily denormalized:
- Product names in fact tables
- Client names in sales
- Avoids joins for common queries

### Batch Processing

- API calls: 50 records per call (Bsale max)
- Database inserts: 1,000 records per batch
- Retry logic for network failures

## Monitoring and Observability

### Logs

All operations logged to:
- Console (stdout)
- JSON files: `logs/bsale_extractor_YYYYMMDD.log`

### Metadata Tracking

`extraction_metadata` table tracks:
- `batch_id`: Unique extraction ID
- `extraction_timestamp`: When extraction ran
- `total_records`: Total records extracted
- `duration_seconds`: Extraction duration
- `success`: Boolean status
- `error_message`: Error details if failed

### Integrity Checks

Run after every extraction:
```bash
python scripts/validate_integrity.py
```

Checks for orphan IDs across all relationships.

## Scalability

### Current Capacity

- Products/Variants: Thousands
- Sales: Millions of transactions
- Clients: Hundreds of thousands

### Future Scaling

- **Horizontal**: Partition tables by date (fact_ventas)
- **Vertical**: Separate OLTP (Bsale) from OLAP (Supabase)
- **Caching**: Redis for hot queries
- **CDN**: Static assets, API responses

## Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| ETL | Python 3.11 | Data extraction/transformation |
| API | FastAPI | REST API backend |
| Database | Supabase/PostgreSQL | Data warehouse |
| Logging | python-json-logger | Structured logging |
| Validation | Pydantic | Data validation |
| CLI | Rich | Beautiful terminal output |
| Frontend | Next.js 14 (future) | Dashboard UI |
| Charts | Recharts (future) | Data visualization |

## Future Enhancements

1. **Real-time Sync**: Webhooks from Bsale for live updates
2. **Incremental Extraction**: Only extract changed records
3. **Machine Learning**: Demand forecasting, product recommendations
4. **Multi-tenant**: Support multiple business entities
5. **Advanced Analytics**: Cohort analysis, customer lifetime value
6. **Data Quality**: Automated anomaly detection
7. **Export**: PDF reports, Excel exports

## Conclusion

MISPA 2025 solves the critical problem of orphan IDs through atomic extraction, ensuring all data is consistent and ready for analytics. The Bronze/Silver/Gold architecture provides flexibility for raw data storage, cleaning, and business-ready analytics.
