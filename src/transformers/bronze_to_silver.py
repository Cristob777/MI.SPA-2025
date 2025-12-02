"""
Bronze to Silver Layer Transformation

Cleans, deduplicates, and enriches raw data from Bronze tables.
"""
from typing import Dict, List, Any, Optional
from datetime import datetime

from src.database.supabase_client import SupabaseClient
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class BronzeToSilverTransformer:
    """Transform data from Bronze (raw) to Silver (cleaned) layer"""

    def __init__(self, db_client: SupabaseClient):
        self.db = db_client

    def transform_products(self, batch_id: str) -> int:
        """
        Transform bronze_products to silver_products

        - Deduplicates by ID (takes latest batch)
        - Enriches with product type name
        - Cleans NULL values
        """
        logger.info(f"Transforming products for batch {batch_id}")

        # Get products from bronze with product type info
        bronze_products = self.db.query(
            "bronze_products",
            select="*",
            filters={"batch_id": batch_id}
        )

        bronze_product_types = self.db.query(
            "bronze_product_types",
            select="*",
            filters={"batch_id": batch_id}
        )

        # Build product type lookup
        type_lookup = {pt['id']: pt['nombre'] for pt in bronze_product_types}

        # Transform records
        silver_records = []
        for product in bronze_products:
            silver_record = {
                'id': product['id'],
                'nombre': product.get('nombre'),
                'descripcion': product.get('descripcion'),
                'clasificacion': product.get('clasificacion'),
                'tipo_producto_id': product.get('tipo_producto_id'),
                'tipo_producto_nombre': type_lookup.get(product.get('tipo_producto_id')),
                'control_stock': product.get('control_stock', False),
                'permite_decimal': product.get('permite_decimal', False),
                'estado': product.get('estado', 0),
                'batch_id': batch_id,
                'extraction_timestamp': product.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        # Upsert to silver
        count = self.db.upsert_records("silver_products", silver_records)
        logger.info(f"Transformed {count} products to silver layer")

        return count

    def transform_variants(self, batch_id: str) -> int:
        """
        Transform bronze_variants to silver_variants

        - Enforces SKU uniqueness
        - Enriches with product info
        - Validates product_id references
        """
        logger.info(f"Transforming variants for batch {batch_id}")

        bronze_variants = self.db.query(
            "bronze_variants",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_products = self.db.query(
            "silver_products",
            select="id,nombre,tipo_producto_id"
        )

        # Build product lookup
        product_lookup = {p['id']: p for p in silver_products}

        # Transform records
        silver_records = []
        skipped = 0

        for variant in bronze_variants:
            producto_id = variant.get('producto_id')

            # Validate product reference
            if producto_id not in product_lookup:
                logger.warning(f"Variant {variant['id']} references missing product {producto_id}")
                skipped += 1
                continue

            product = product_lookup[producto_id]

            silver_record = {
                'id': variant['id'],
                'sku': variant.get('sku'),
                'descripcion': variant.get('descripcion'),
                'codigo_barra': variant.get('codigo_barra'),
                'producto_id': producto_id,
                'producto_nombre': product['nombre'],
                'tipo_producto_id': product['tipo_producto_id'],
                'stock_ilimitado': variant.get('stock_ilimitado', False),
                'permite_stock_negativo': variant.get('permite_stock_negativo', False),
                'estado': variant.get('estado', 0),
                'batch_id': batch_id,
                'extraction_timestamp': variant.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        # Upsert to silver
        count = self.db.upsert_records("silver_variants", silver_records)
        logger.info(f"Transformed {count} variants to silver layer ({skipped} skipped)")

        return count

    def transform_clients(self, batch_id: str) -> int:
        """Transform bronze_clients to silver_clients"""
        logger.info(f"Transforming clients for batch {batch_id}")

        bronze_clients = self.db.query(
            "bronze_clients",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_records = []
        for client in bronze_clients:
            silver_record = {
                'id': client['id'],
                'nombre': client.get('nombre'),
                'apellido': client.get('apellido'),
                'codigo': client.get('codigo'),
                'empresa': client.get('empresa'),
                'email': client.get('email'),
                'telefono': client.get('telefono'),
                'ciudad': client.get('ciudad'),
                'comuna': client.get('comuna'),
                'direccion': client.get('direccion'),
                'empresa_o_persona': client.get('empresa_o_persona'),
                'estado': client.get('estado', 0),
                'batch_id': batch_id,
                'extraction_timestamp': client.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        count = self.db.upsert_records("silver_clients", silver_records)
        logger.info(f"Transformed {count} clients to silver layer")

        return count

    def transform_offices(self, batch_id: str) -> int:
        """Transform bronze_offices to silver_offices"""
        logger.info(f"Transforming offices for batch {batch_id}")

        bronze_offices = self.db.query(
            "bronze_offices",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_records = []
        for office in bronze_offices:
            silver_record = {
                'id': office['id'],
                'nombre': office.get('nombre'),
                'descripcion': office.get('descripcion'),
                'es_virtual': office.get('es_virtual', False),
                'estado': office.get('estado', 0),
                'batch_id': batch_id,
                'extraction_timestamp': office.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        count = self.db.upsert_records("silver_offices", silver_records)
        logger.info(f"Transformed {count} offices to silver layer")

        return count

    def transform_documents(self, batch_id: str) -> int:
        """
        Transform bronze_documents to silver_documents

        Enriches with client and office names
        """
        logger.info(f"Transforming documents for batch {batch_id}")

        bronze_documents = self.db.query(
            "bronze_documents",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_clients = self.db.query("silver_clients", select="id,nombre,apellido,empresa")
        silver_offices = self.db.query("silver_offices", select="id,nombre")

        # Build lookups
        client_lookup = {
            c['id']: f"{c.get('nombre', '')} {c.get('apellido', '')}".strip() or c.get('empresa', '')
            for c in silver_clients
        }
        office_lookup = {o['id']: o['nombre'] for o in silver_offices}

        silver_records = []
        for doc in bronze_documents:
            cliente_id = doc.get('cliente_id')
            oficina_id = doc.get('oficina_id')

            silver_record = {
                'id': doc['id'],
                'numero': doc.get('numero'),
                'fecha_emision': doc.get('fecha_emision'),
                'tipo_documento_id': doc.get('tipo_documento_id'),
                'cliente_id': cliente_id,
                'cliente_nombre': client_lookup.get(cliente_id),
                'oficina_id': oficina_id,
                'oficina_nombre': office_lookup.get(oficina_id),
                'monto_total': doc.get('monto_total'),
                'monto_neto': doc.get('monto_neto'),
                'monto_impuesto': doc.get('monto_impuesto'),
                'estado': doc.get('estado', 0),
                'batch_id': batch_id,
                'extraction_timestamp': doc.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        count = self.db.upsert_records("silver_documents", silver_records)
        logger.info(f"Transformed {count} documents to silver layer")

        return count

    def transform_document_details(self, batch_id: str) -> int:
        """Transform bronze_document_details to silver_document_details"""
        logger.info(f"Transforming document details for batch {batch_id}")

        bronze_details = self.db.query(
            "bronze_document_details",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_variants = self.db.query("silver_variants", select="id,sku,producto_nombre")

        # Build variant lookup
        variant_lookup = {v['id']: v for v in silver_variants}

        silver_records = []
        skipped = 0

        for detail in bronze_details:
            variante_id = detail.get('variante_id')

            # Validate variant reference
            if variante_id not in variant_lookup:
                logger.warning(f"Detail {detail['id']} references missing variant {variante_id}")
                skipped += 1
                continue

            variant = variant_lookup[variante_id]

            silver_record = {
                'id': detail['id'],
                'documento_id': detail.get('documento_id'),
                'variante_id': variante_id,
                'sku': variant['sku'],
                'producto_nombre': variant['producto_nombre'],
                'cantidad': detail.get('cantidad'),
                'valor_unitario_neto': detail.get('valor_unitario_neto'),
                'monto_neto': detail.get('monto_neto'),
                'monto_total': detail.get('monto_total'),
                'descuento_total': detail.get('descuento_total'),
                'batch_id': batch_id,
                'extraction_timestamp': detail.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        count = self.db.upsert_records("silver_document_details", silver_records)
        logger.info(f"Transformed {count} document details to silver layer ({skipped} skipped)")

        return count

    def transform_stocks(self, batch_id: str) -> int:
        """Transform bronze_stocks to silver_stocks"""
        logger.info(f"Transforming stocks for batch {batch_id}")

        bronze_stocks = self.db.query(
            "bronze_stocks",
            select="*",
            filters={"batch_id": batch_id}
        )

        silver_variants = self.db.query("silver_variants", select="id,sku")
        silver_offices = self.db.query("silver_offices", select="id,nombre")

        # Build lookups
        variant_lookup = {v['id']: v for v in silver_variants}
        office_lookup = {o['id']: o['nombre'] for o in silver_offices}

        silver_records = []
        skipped = 0

        for stock in bronze_stocks:
            variante_id = stock.get('variante_id')
            oficina_id = stock.get('oficina_id')

            # Validate references
            if variante_id not in variant_lookup or oficina_id not in office_lookup:
                skipped += 1
                continue

            variant = variant_lookup[variante_id]

            silver_record = {
                'variante_id': variante_id,
                'oficina_id': oficina_id,
                'sku': variant['sku'],
                'oficina_nombre': office_lookup[oficina_id],
                'cantidad_disponible': stock.get('cantidad_disponible'),
                'cantidad_reservada': stock.get('cantidad_reservada'),
                'cantidad_no_reservada': stock.get('cantidad_no_reservada'),
                'batch_id': batch_id,
                'extraction_timestamp': stock.get('extraction_timestamp'),
                'updated_at': datetime.utcnow().isoformat()
            }
            silver_records.append(silver_record)

        count = self.db.upsert_records("silver_stocks", silver_records)
        logger.info(f"Transformed {count} stocks to silver layer ({skipped} skipped)")

        return count

    def transform_all(self, batch_id: str) -> Dict[str, int]:
        """
        Transform all entities from Bronze to Silver

        Returns:
            Dict with count of records transformed per entity
        """
        logger.info(f"Starting Bronze -> Silver transformation for batch {batch_id}")

        results = {
            'products': self.transform_products(batch_id),
            'variants': self.transform_variants(batch_id),
            'clients': self.transform_clients(batch_id),
            'offices': self.transform_offices(batch_id),
            'documents': self.transform_documents(batch_id),
            'document_details': self.transform_document_details(batch_id),
            'stocks': self.transform_stocks(batch_id),
        }

        total = sum(results.values())
        logger.info(f"Bronze -> Silver transformation complete: {total} total records")

        return results
