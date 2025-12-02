"""
MISPA 2025 FastAPI Backend

Provides REST API endpoints for querying the data warehouse.
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel

from src.database.supabase_client import get_supabase_client
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(
    title="MISPA 2025 BI API",
    description="Business Intelligence API for MISPA - Unified Bsale and WooCommerce data",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Response Models
class ProductResponse(BaseModel):
    variant_id: int
    sku: str
    nombre_web: Optional[str]
    nombre_bsale: Optional[str]
    categoria_web: Optional[str]
    marca_web: Optional[str]
    brand_id: str
    reconciled: bool
    stock_ilimitado: bool

class SalesResponse(BaseModel):
    documento_id: int
    fecha_emision: date
    sku: str
    producto_nombre: str
    cantidad: float
    monto_total: float
    cliente_nombre: Optional[str]
    brand_id: str

class StockResponse(BaseModel):
    sku: str
    producto_nombre: str
    oficina_nombre: str
    cantidad_disponible: float
    brand_id: str

class SalesSummaryResponse(BaseModel):
    periodo: str
    brand_id: str
    num_ventas: int
    monto_total: float
    cantidad_total: float

class BatchInfoResponse(BaseModel):
    batch_id: str
    extraction_timestamp: str
    total_records: int
    success: bool
    entities_extracted: List[str]

# Endpoints

@app.get("/")
def root():
    """API root"""
    return {
        "name": "MISPA 2025 BI API",
        "version": "1.0.0",
        "description": "Business Intelligence API for unified Bsale and WooCommerce data",
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    try:
        db = get_supabase_client()
        # Simple query to check connection
        db.query("extraction_metadata", limit=1)
        return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable")

@app.get("/api/v1/productos", response_model=List[ProductResponse])
def get_productos(
    brand_id: Optional[str] = Query(None, description="Filter by brand: bluefishing, epicbike"),
    reconciled: Optional[bool] = Query(None, description="Filter by reconciliation status"),
    limit: int = Query(100, le=1000, description="Maximum results")
):
    """
    Get unified products

    Returns products from dim_productos_unificada with Bsale + WooCommerce data
    """
    db = get_supabase_client()

    try:
        filters = {}
        if brand_id:
            filters['brand_id'] = brand_id
        if reconciled is not None:
            filters['reconciled'] = reconciled

        products = db.query(
            "dim_productos_unificada",
            select="variant_id,sku,nombre_web,nombre_bsale,categoria_web,marca_web,"
                   "brand_id,reconciled,stock_ilimitado",
            filters=filters,
            limit=limit
        )

        return products

    except Exception as e:
        logger.error(f"Error fetching products: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/ventas", response_model=List[SalesResponse])
def get_ventas(
    brand_id: Optional[str] = Query(None, description="Filter by brand"),
    fecha_desde: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(100, le=10000, description="Maximum results")
):
    """
    Get sales transactions

    Returns sales from fact_ventas with filters
    """
    db = get_supabase_client()

    try:
        # Build query manually for date range
        query = db.client.table("fact_ventas").select(
            "documento_id,fecha_emision,sku,producto_nombre,cantidad,monto_total,"
            "cliente_nombre,brand_id"
        )

        if brand_id:
            query = query.eq("brand_id", brand_id)

        if fecha_desde:
            query = query.gte("fecha_emision", fecha_desde.isoformat())

        if fecha_hasta:
            query = query.lte("fecha_emision", fecha_hasta.isoformat())

        query = query.order("fecha_emision", desc=True).limit(limit)

        response = query.execute()
        return response.data

    except Exception as e:
        logger.error(f"Error fetching ventas: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/stock", response_model=List[StockResponse])
def get_stock(
    brand_id: Optional[str] = Query(None, description="Filter by brand"),
    sku: Optional[str] = Query(None, description="Filter by SKU"),
    limit: int = Query(100, le=1000, description="Maximum results")
):
    """
    Get current stock levels

    Returns stock from fact_stock
    """
    db = get_supabase_client()

    try:
        filters = {}
        if brand_id:
            filters['brand_id'] = brand_id
        if sku:
            filters['sku'] = sku

        stock = db.query(
            "fact_stock",
            select="sku,producto_nombre,oficina_nombre,cantidad_disponible,brand_id",
            filters=filters,
            limit=limit
        )

        return stock

    except Exception as e:
        logger.error(f"Error fetching stock: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/ventas/por-mes", response_model=List[SalesSummaryResponse])
def get_ventas_por_mes(
    brand_id: Optional[str] = Query(None, description="Filter by brand"),
    limit: int = Query(12, le=120, description="Number of months")
):
    """
    Get sales summary by month

    Returns aggregated sales from ventas_por_mes view
    """
    db = get_supabase_client()

    try:
        filters = {}
        if brand_id:
            filters['brand_id'] = brand_id

        # Query the view
        query = db.client.table("ventas_por_mes").select(
            "año,mes,brand_id,num_ventas,cantidad_total,monto_total"
        )

        if brand_id:
            query = query.eq("brand_id", brand_id)

        query = query.order("año", desc=True).order("mes", desc=True).limit(limit)

        response = query.execute()

        # Format response
        results = []
        for row in response.data:
            results.append({
                "periodo": f"{row['año']}-{str(row['mes']).zfill(2)}",
                "brand_id": row['brand_id'],
                "num_ventas": row['num_ventas'],
                "monto_total": row['monto_total'],
                "cantidad_total": row['cantidad_total']
            })

        return results

    except Exception as e:
        logger.error(f"Error fetching ventas por mes: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/top-productos")
def get_top_productos(
    brand_id: Optional[str] = Query(None, description="Filter by brand"),
    limit: int = Query(10, le=100, description="Number of products")
):
    """
    Get top selling products

    Returns top products from top_productos view
    """
    db = get_supabase_client()

    try:
        query = db.client.table("top_productos").select("*")

        if brand_id:
            query = query.eq("brand_id", brand_id)

        query = query.order("monto_total", desc=True).limit(limit)

        response = query.execute()
        return response.data

    except Exception as e:
        logger.error(f"Error fetching top productos: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/batches/latest", response_model=BatchInfoResponse)
def get_latest_batch():
    """Get information about the most recent extraction batch"""
    db = get_supabase_client()

    try:
        batch = db.get_latest_batch()

        if not batch:
            raise HTTPException(status_code=404, detail="No batches found")

        return batch

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching latest batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/batches/{batch_id}", response_model=BatchInfoResponse)
def get_batch_info(batch_id: str):
    """Get information about a specific batch"""
    db = get_supabase_client()

    try:
        batch = db.get_batch_info(batch_id)

        if not batch:
            raise HTTPException(status_code=404, detail=f"Batch {batch_id} not found")

        return batch

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching batch info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/stats/summary")
def get_stats_summary():
    """Get overall system statistics"""
    db = get_supabase_client()

    try:
        # Get counts from Gold layer
        productos_count = len(db.query("dim_productos_unificada", select="variant_id", limit=100000))
        ventas_count = len(db.query("fact_ventas", select="id", limit=100000))
        clientes_count = len(db.query("dim_clientes", select="id", limit=100000))

        # Get latest batch
        latest_batch = db.get_latest_batch()

        return {
            "productos_total": productos_count,
            "ventas_total": ventas_count,
            "clientes_total": clientes_count,
            "ultima_extraccion": latest_batch.get('extraction_timestamp') if latest_batch else None,
            "ultimo_batch_id": latest_batch.get('batch_id') if latest_batch else None
        }

    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Run with: uvicorn src.api.main:app --reload --port 8000
