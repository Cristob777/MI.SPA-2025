"""
Silver to Gold Layer Transformation

Creates business-ready analytics tables from cleaned Silver data.
"""
from typing import Dict, List, Any, Optional
from datetime import datetime

from src.database.supabase_client import SupabaseClient
from src.reconciliation.sku_matcher import reconcile_products
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class SilverToGoldTransformer:
    """Transform data from Silver (cleaned) to Gold (analytics) layer"""

    def __init__(self, db_client: SupabaseClient):
        self.db = db_client

    def create_dim_productos_unificada(
        self,
        batch_id: str,
        woocommerce_products: Optional[List[Dict]] = None
    ) -> int:
        """
        Create unified product dimension with Bsale + WooCommerce reconciliation

        Args:
            batch_id: Current batch ID
            woocommerce_products: Optional WooCommerce product data for reconciliation

        Returns:
            Number of products created
        """
        logger.info("Creating dim_productos_unificada")

        # Get silver variants with product and type info
        variants = self.db.query(
            "silver_variants",
            select="id,sku,descripcion,codigo_barra,producto_id,producto_nombre,"
                   "tipo_producto_id,stock_ilimitado,permite_stock_negativo,estado"
        )

        if not variants:
            logger.warning("No variants found in silver layer")
            return 0

        # If WooCommerce data provided, perform reconciliation
        if woocommerce_products:
            logger.info(f"Reconciling with {len(woocommerce_products)} WooCommerce products")
            unified_products, reconciliation_result = reconcile_products(
                variants,
                woocommerce_products
            )

            logger.info(
                f"Reconciliation: {reconciliation_result.matched}/{reconciliation_result.total_bsale} "
                f"matched ({reconciliation_result.match_rate:.1f}%)"
            )
        else:
            logger.warning("No WooCommerce data provided - creating unreconciled entries")
            # Create entries from Bsale only
            unified_products = []
            for variant in variants:
                product = {
                    'variant_id': variant['id'],
                    'sku': variant['sku'],
                    'producto_id': variant['producto_id'],
                    'nombre_bsale': variant['descripcion'],
                    'descripcion_bsale': variant['descripcion'],
                    'tipo_producto_id': variant['tipo_producto_id'],
                    'codigo_barra': variant['codigo_barra'],
                    'stock_ilimitado': variant['stock_ilimitado'],
                    'permite_stock_negativo': variant['permite_stock_negativo'],
                    'nombre_web': None,
                    'categoria_web': None,
                    'subcategoria_web': None,
                    'marca_web': None,
                    'descripcion_web': None,
                    'brand_id': 'unknown',
                    'reconciled': False,
                    'estado': variant['estado'],
                }
                unified_products.append(product)

        # Add metadata
        for product in unified_products:
            product['batch_id'] = batch_id
            product['updated_at'] = datetime.utcnow().isoformat()
            if product.get('reconciled'):
                product['reconciliation_date'] = datetime.utcnow().isoformat()

        # Upsert to dim_productos_unificada
        count = self.db.upsert_records("dim_productos_unificada", unified_products)
        logger.info(f"Created {count} unified product entries")

        return count

    def create_fact_ventas(self, batch_id: str) -> int:
        """
        Create fact_ventas table from document details

        Joins with dim_productos_unificada to get brand_id and other dimensions
        """
        logger.info("Creating fact_ventas")

        # Get document details with document info
        details = self.db.query(
            "silver_document_details",
            select="id,documento_id,variante_id,sku,producto_nombre,cantidad,"
                   "valor_unitario_neto,monto_neto,monto_total,descuento_total"
        )

        documents = self.db.query(
            "silver_documents",
            select="id,fecha_emision,cliente_id,cliente_nombre,oficina_id,oficina_nombre,monto_impuesto"
        )

        dim_productos = self.db.query(
            "dim_productos_unificada",
            select="variant_id,brand_id"
        )

        # Build lookups
        doc_lookup = {d['id']: d for d in documents}
        product_lookup = {p['variant_id']: p for p in dim_productos}

        # Create fact records
        fact_records = []
        skipped = 0

        for detail in details:
            documento_id = detail['documento_id']
            variante_id = detail['variante_id']

            # Validate references
            if documento_id not in doc_lookup:
                logger.warning(f"Detail {detail['id']} references missing document {documento_id}")
                skipped += 1
                continue

            doc = doc_lookup[documento_id]

            # Get product info (brand_id)
            product = product_lookup.get(variante_id, {})

            fact_record = {
                'documento_id': documento_id,
                'variante_id': variante_id,
                'cliente_id': doc.get('cliente_id'),
                'oficina_id': doc.get('oficina_id'),
                'sku': detail['sku'],
                'producto_nombre': detail['producto_nombre'],
                'cliente_nombre': doc.get('cliente_nombre'),
                'oficina_nombre': doc.get('oficina_nombre'),
                'brand_id': product.get('brand_id', 'unknown'),
                'fecha_emision': doc['fecha_emision'],
                'cantidad': detail['cantidad'],
                'valor_unitario_neto': detail['valor_unitario_neto'],
                'monto_neto': detail['monto_neto'],
                'monto_total': detail['monto_total'],
                'descuento_total': detail.get('descuento_total', 0),
                'monto_impuesto': doc.get('monto_impuesto', 0),
                'batch_id': batch_id,
            }
            fact_records.append(fact_record)

        # Insert fact records (append-only, no upsert)
        if fact_records:
            count = self.db.insert_records("fact_ventas", fact_records)
            logger.info(f"Created {count} fact_ventas records ({skipped} skipped)")
        else:
            logger.warning("No fact_ventas records to insert")
            count = 0

        return count

    def create_fact_stock(self, batch_id: str) -> int:
        """
        Create fact_stock table from silver_stocks

        Joins with dim_productos_unificada to get brand_id
        """
        logger.info("Creating fact_stock")

        stocks = self.db.query(
            "silver_stocks",
            select="variante_id,oficina_id,sku,oficina_nombre,cantidad_disponible,"
                   "cantidad_reservada,cantidad_no_reservada"
        )

        dim_productos = self.db.query(
            "dim_productos_unificada",
            select="variant_id,nombre_bsale,nombre_web,brand_id"
        )

        # Build product lookup
        product_lookup = {p['variant_id']: p for p in dim_productos}

        fact_records = []
        for stock in stocks:
            variante_id = stock['variante_id']
            product = product_lookup.get(variante_id, {})

            fact_record = {
                'variante_id': variante_id,
                'oficina_id': stock['oficina_id'],
                'sku': stock['sku'],
                'producto_nombre': product.get('nombre_web') or product.get('nombre_bsale'),
                'oficina_nombre': stock['oficina_nombre'],
                'brand_id': product.get('brand_id', 'unknown'),
                'cantidad_disponible': stock['cantidad_disponible'],
                'cantidad_reservada': stock['cantidad_reservada'],
                'cantidad_no_reservada': stock['cantidad_no_reservada'],
                'batch_id': batch_id,
            }
            fact_records.append(fact_record)

        count = self.db.upsert_records("fact_stock", fact_records)
        logger.info(f"Created {count} fact_stock records")

        return count

    def create_dim_clientes(self, batch_id: str) -> int:
        """Create dim_clientes from silver_clients"""
        logger.info("Creating dim_clientes")

        clients = self.db.query("silver_clients", select="*")

        dim_records = []
        for client in clients:
            # Determine tipo (empresa or persona)
            tipo = 'empresa' if client.get('empresa_o_persona') == 1 else 'persona'

            dim_record = {
                'id': client['id'],
                'nombre': client.get('nombre'),
                'apellido': client.get('apellido'),
                'empresa': client.get('empresa'),
                'email': client.get('email'),
                'telefono': client.get('telefono'),
                'ciudad': client.get('ciudad'),
                'comuna': client.get('comuna'),
                'tipo': tipo,
                'estado': client.get('estado', 0),
                'batch_id': batch_id,
                'updated_at': datetime.utcnow().isoformat()
            }
            dim_records.append(dim_record)

        count = self.db.upsert_records("dim_clientes", dim_records)
        logger.info(f"Created {count} dim_clientes records")

        return count

    def create_dim_oficinas(self, batch_id: str) -> int:
        """Create dim_oficinas from silver_offices"""
        logger.info("Creating dim_oficinas")

        offices = self.db.query("silver_offices", select="*")

        dim_records = []
        for office in offices:
            dim_record = {
                'id': office['id'],
                'nombre': office.get('nombre'),
                'descripcion': office.get('descripcion'),
                'es_virtual': office.get('es_virtual', False),
                'estado': office.get('estado', 0),
                'batch_id': batch_id,
                'updated_at': datetime.utcnow().isoformat()
            }
            dim_records.append(dim_record)

        count = self.db.upsert_records("dim_oficinas", dim_records)
        logger.info(f"Created {count} dim_oficinas records")

        return count

    def transform_all(
        self,
        batch_id: str,
        woocommerce_products: Optional[List[Dict]] = None
    ) -> Dict[str, int]:
        """
        Transform all entities from Silver to Gold

        Args:
            batch_id: Current batch ID
            woocommerce_products: Optional WooCommerce data for reconciliation

        Returns:
            Dict with count of records transformed per table
        """
        logger.info(f"Starting Silver -> Gold transformation for batch {batch_id}")

        results = {
            'dim_productos_unificada': self.create_dim_productos_unificada(batch_id, woocommerce_products),
            'dim_clientes': self.create_dim_clientes(batch_id),
            'dim_oficinas': self.create_dim_oficinas(batch_id),
            'fact_ventas': self.create_fact_ventas(batch_id),
            'fact_stock': self.create_fact_stock(batch_id),
        }

        total = sum(results.values())
        logger.info(f"Silver -> Gold transformation complete: {total} total records")

        return results
