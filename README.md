# MISPA 2025 - Business Intelligence System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

MISPA 2025 is a Business Intelligence system that unifies transactional data from Bsale with product information from two e-commerce websites: BlueFishing.cl and EpicBike.cl.

### Key Architecture Principles

1. **MISPA** is the legal business entity that owns all data
2. **Bsale** is the ONLY source of truth for transactions, stock, invoices, payments
3. **EpicBike.cl and BlueFishing.cl** are commercial storefronts providing naming and categories
4. **variant_id** is the canonical key for all product/sales joins
5. **SKU (variants.code)** is the reconciliation key between Bsale and WooCommerce

## Critical: Atomic Extraction

Previous implementation failed with **82.6% orphan IDs** due to entities being extracted at different times.

**Solution**: All entities are extracted with the same `batch_id` and timestamp window, guaranteeing referential integrity.

## Data Architecture

```
BSALE API (Source of Truth)
    ↓
ATOMIC EXTRACTION (same batch_id)
    ├── products
    ├── variants (SKU = code field)
    ├── product_types
    ├── documents
    ├── document_details
    ├── clients
    ├── offices
    ├── stocks
    └── payments
    ↓
SUPABASE Data Warehouse
    ├── Bronze: Raw data (append-only)
    ├── Silver: Cleaned, normalized
    └── Gold: Business-ready analytics
```

## Quick Start

### 1. Setup Environment

```bash
# Clone repository
git clone <repo-url>
cd MI.SPA-2025

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials
```

### 2. Test Bsale Connection

```bash
python scripts/test_bsale_connection.py
```

### 3. Run Atomic Extraction

```bash
# Full extraction with validation
python run_extraction.py --validate

# Specific entities only
python run_extraction.py --entities products,variants,stocks

# Dry run (no database writes)
python run_extraction.py --dry-run
```

### 4. Start API Server

```bash
uvicorn src.api.main:app --reload --port 8000
```

## Project Structure

```
MI.SPA-2025/
├── src/
│   ├── extractors/
│   │   ├── bsale_extractor.py      # Atomic API extraction
│   │   └── field_mappings.py       # camelCase → snake_case
│   ├── transformers/
│   │   ├── bronze_to_silver.py     # Data cleaning
│   │   └── silver_to_gold.py       # Analytics tables
│   ├── reconciliation/
│   │   └── sku_matcher.py          # Bsale ↔ WooCommerce
│   ├── database/
│   │   ├── supabase_client.py      # Database connection
│   │   └── schemas.py               # Table definitions
│   ├── api/
│   │   └── main.py                  # FastAPI endpoints
│   └── utils/
│       ├── logger.py
│       └── validators.py
├── scripts/
│   ├── setup_supabase_schema.py
│   └── test_bsale_connection.py
├── supabase/
│   └── migrations/
├── tests/
├── run_extraction.py
├── requirements.txt
└── README.md
```

## Bsale API Endpoints

| Entity | Endpoint | Key Fields | Expand |
|--------|----------|-----------|---------|
| Products | `/products.json` | id, name | product_type |
| Variants | `/variants.json` | id, **code (SKU)**, product_id | product |
| Product Types | `/product_types.json` | id, name | - |
| Documents | `/documents.json` | id, number, date, client_id | document_type,office,client,details |
| Clients | `/clients.json` | id, name, email | - |
| Offices | `/offices.json` | id, name | - |
| Stocks | `/stocks.json` | variant_id, office_id, quantity | - |
| Payments | `/payments.json` | id, amount, date | - |

## Web Store Categories

### BlueFishing.cl (542 products)
- **Señuelos** (104): Jig, Mar, Ríos, Vinilos
- **Carretes** (58): Spinning, Baitcasting
- **Cañas** (89): Mar, Río, Jigging
- **Vestimenta** (62), Anzuelos (37), Lineas (34)
- Brands: BADFISH, VARIVAS, TSURINOYA, SAKANA, APIA, BKK, MEIHO

### EpicBike.cl
- **MTB**: Lynx Race, Lynx SLS, Ultimate, Spike
- **Carretera**: Ultralight, Aerolight, SL1
- **Repuestos**: Rodamientos (PRO, Endurance)
- Brands: BH, LIMAR, ISB

## Validation & Monitoring

```bash
# Check referential integrity
python scripts/validate_integrity.py

# View extraction statistics
python scripts/show_stats.py --batch-id <batch_id>

# Monitor orphan IDs
python scripts/check_orphans.py
```

## Tech Stack

- **Backend**: Python 3.11 + FastAPI
- **Database**: Supabase/PostgreSQL
- **ETL**: Custom atomic extractor
- **Frontend**: Next.js 14 + Tailwind (future)
- **Analytics**: Recharts (future)

## Naming Conventions

- **SQL/Database**: snake_case (`product_id`, `codigo_barra`)
- **Python**: snake_case (functions, variables)
- **TypeScript/JS**: camelCase (`productId`, `codigoBarra`)
- **Classes**: PascalCase (`BsaleExtractor`, `ProductModel`)

## License

MIT

## Support

For issues or questions, contact the MISPA development team.
