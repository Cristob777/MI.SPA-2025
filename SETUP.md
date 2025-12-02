# MISPA 2025 - Setup Guide

Complete guide to setting up and running the MISPA 2025 Business Intelligence system.

## Prerequisites

- Python 3.11 or higher
- Supabase account and project
- Bsale API access token
- Git

## Step 1: Clone and Setup Environment

```bash
# Clone repository
git clone <repository-url>
cd MI.SPA-2025

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configure Environment Variables

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use your preferred editor
```

Required environment variables:

```env
# Bsale API
BSALE_TOKEN=your_bsale_token_here
BSALE_BASE_URL=https://api.bsale.io/v1

# Supabase
SUPABASE_URL=your_supabase_url
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_KEY=your_service_key  # Optional, but recommended
```

## Step 3: Setup Supabase Database Schema

### Option A: Using Supabase Dashboard (Recommended)

1. Go to your Supabase project dashboard
2. Navigate to **SQL Editor**
3. Execute each migration file in order:

```sql
-- Execute supabase/migrations/001_bronze_layer.sql
-- Then execute supabase/migrations/002_silver_layer.sql
-- Finally execute supabase/migrations/003_gold_layer.sql
```

### Option B: Using psql

```bash
# Get your connection string from Supabase dashboard
# Then run:

psql "postgresql://..." -f supabase/migrations/001_bronze_layer.sql
psql "postgresql://..." -f supabase/migrations/002_silver_layer.sql
psql "postgresql://..." -f supabase/migrations/003_gold_layer.sql
```

### Option C: Using Supabase CLI

```bash
# Install Supabase CLI
npm install -g supabase

# Link to your project
supabase link --project-ref your_project_ref

# Push migrations
supabase db push
```

You can also run the setup helper:

```bash
python scripts/setup_supabase_schema.py
```

This will show you instructions for all three methods.

## Step 4: Test Bsale Connection

```bash
python scripts/test_bsale_connection.py
```

This will:
- Verify your Bsale API credentials
- Test connectivity to key endpoints
- Display counts of available data

Expected output:
```
✓ Products Count: 150
✓ Variants Count: 542
✓ Clients Count: 230
✓ Documents Count: 1,250
✓ Offices Count: 3
```

## Step 5: Run First Extraction

### Quick Test (Dry Run)

```bash
# Test extraction without loading to database
python run_extraction.py --dry-run --validate
```

### Full Extraction

```bash
# Extract all entities with validation
python run_extraction.py --validate
```

This will:
1. Extract all entities from Bsale with the same batch_id
2. Validate referential integrity (no orphan IDs)
3. Load to Bronze layer (raw data)
4. Transform to Silver layer (cleaned data)
5. Transform to Gold layer (analytics tables)

### Partial Extraction

```bash
# Extract specific entities only
python run_extraction.py --entities products,variants,stocks --validate
```

## Step 6: Validate Data Integrity

After extraction, validate that atomic extraction worked correctly:

```bash
python scripts/validate_integrity.py
```

Expected output:
```
✓ All integrity checks PASSED
No orphan IDs found - atomic extraction was successful!
```

If you see orphan IDs, the extraction didn't work atomically and should be re-run.

## Step 7: Start API Server

```bash
# Start FastAPI server
uvicorn src.api.main:app --reload --port 8000
```

The API will be available at:
- http://localhost:8000
- API documentation: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## API Endpoints

### Products

```bash
# Get all products
curl http://localhost:8000/api/v1/productos

# Filter by brand
curl http://localhost:8000/api/v1/productos?brand_id=bluefishing

# Get reconciled products only
curl http://localhost:8000/api/v1/productos?reconciled=true
```

### Sales

```bash
# Get recent sales
curl http://localhost:8000/api/v1/ventas?limit=10

# Filter by brand and date range
curl "http://localhost:8000/api/v1/ventas?brand_id=epicbike&fecha_desde=2024-01-01"

# Get monthly sales summary
curl http://localhost:8000/api/v1/ventas/por-mes
```

### Stock

```bash
# Get current stock
curl http://localhost:8000/api/v1/stock

# Filter by brand
curl http://localhost:8000/api/v1/stock?brand_id=bluefishing

# Search by SKU
curl http://localhost:8000/api/v1/stock?sku=BF-JIG-001
```

### Analytics

```bash
# Get top products
curl http://localhost:8000/api/v1/top-productos?limit=10

# Get system stats
curl http://localhost:8000/api/v1/stats/summary

# Get latest batch info
curl http://localhost:8000/api/v1/batches/latest
```

## Scheduled Extraction (Production)

For production, schedule regular extractions using cron or similar:

```bash
# Edit crontab
crontab -e

# Add daily extraction at 2 AM
0 2 * * * cd /path/to/MI.SPA-2025 && /path/to/venv/bin/python run_extraction.py --validate >> /var/log/mispa/extraction.log 2>&1
```

Or use a systemd timer, Airflow, or other scheduling system.

## Monitoring

### Check Logs

```bash
# View extraction logs
tail -f logs/bsale_extractor_*.log

# View transformation logs
tail -f logs/bronze_to_silver_*.log
```

### Monitor Batches

```python
from src.database.supabase_client import get_supabase_client

db = get_supabase_client()

# Get latest batch
latest = db.get_latest_batch()
print(f"Last extraction: {latest['extraction_timestamp']}")
print(f"Total records: {latest['total_records']}")
print(f"Success: {latest['success']}")
```

### Validate Integrity Regularly

```bash
# Check latest batch
python scripts/validate_integrity.py

# Check specific batch
python scripts/validate_integrity.py --batch-id abc-123-def
```

## Troubleshooting

### Issue: "Referential integrity validation FAILED"

This means orphan IDs were detected. Possible causes:
- Entities extracted at different times (non-atomic)
- Network interruption during extraction
- API rate limiting

**Solution**: Re-run extraction:
```bash
python run_extraction.py --validate
```

### Issue: "Database unavailable" or connection errors

Check:
1. Supabase credentials in `.env`
2. Network connectivity
3. Supabase project status

```bash
# Test connection
python -c "from src.database.supabase_client import get_supabase_client; get_supabase_client()"
```

### Issue: Bsale API errors

Check:
1. API token is valid
2. Rate limits not exceeded
3. Network connectivity

```bash
# Test Bsale connection
python scripts/test_bsale_connection.py
```

### Issue: Missing WooCommerce data

The system works without WooCommerce data, but products will be unreconciled:
- `reconciled = false`
- `brand_id = 'unknown'`
- No `nombre_web`, `categoria_web`, etc.

To add WooCommerce data later:
1. Extract WooCommerce products to JSON
2. Pass to transformation: `silver_transformer.transform_all(batch_id, woocommerce_products)`

## Performance Tuning

### Batch Size

Adjust batch size for API calls:

```bash
python run_extraction.py --batch-size 25  # Smaller batches, more API calls
python run_extraction.py --batch-size 50  # Larger batches (Bsale max)
```

### Parallel Extraction

Future enhancement: Extract independent entities in parallel.

### Database Indexing

All critical indexes are created by migrations. Monitor query performance:

```sql
-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

## Data Reconciliation with WooCommerce

### Prepare WooCommerce Data

Export products from WooCommerce with required fields:
```json
[
  {
    "sku": "BF-JIG-001",
    "name": "Jig Bad Fish 20g",
    "category": "Señuelos",
    "subcategory": "Jig",
    "brand": "BADFISH",
    "brand_id": "bluefishing",
    "description": "..."
  }
]
```

### Run Reconciliation

```python
from src.transformers.silver_to_gold import SilverToGoldTransformer
from src.database.supabase_client import get_supabase_client
import json

# Load WooCommerce data
with open('woocommerce_products.json') as f:
    woo_products = json.load(f)

# Run transformation with reconciliation
db = get_supabase_client()
transformer = SilverToGoldTransformer(db)

batch_id = "your-batch-id"
transformer.create_dim_productos_unificada(batch_id, woo_products)
```

### Check Reconciliation Results

```bash
# Query reconciliation stats
psql "connection_string" -c "
SELECT
    brand_id,
    COUNT(*) as total,
    SUM(CASE WHEN reconciled THEN 1 ELSE 0 END) as reconciled,
    ROUND(SUM(CASE WHEN reconciled THEN 1 ELSE 0 END)::numeric / COUNT(*) * 100, 2) as match_rate
FROM dim_productos_unificada
GROUP BY brand_id;
"
```

## Next Steps

1. **Frontend**: Build dashboard with Next.js + Recharts
2. **Real-time sync**: Implement webhooks from Bsale
3. **Advanced analytics**: Add more Gold layer views
4. **Machine learning**: Product recommendations, demand forecasting
5. **Multi-tenant**: Support multiple business entities

## Support

For issues or questions:
- Check logs in `logs/` directory
- Review API documentation at `/docs`
- Validate integrity with `validate_integrity.py`
- Inspect database directly via Supabase dashboard

## Architecture Reference

```
BSALE API (Source of Truth)
    ↓
ATOMIC EXTRACTION (same batch_id)
    ├── products, variants, stocks, documents, etc.
    ↓
BRONZE LAYER (Raw, append-only)
    ↓
SILVER LAYER (Cleaned, deduplicated)
    ↓
GOLD LAYER (Analytics-ready)
    ├── dim_productos_unificada (with WooCommerce reconciliation)
    ├── fact_ventas (sales transactions)
    ├── fact_stock (current stock)
    └── Analytics views
```

## License

MIT
