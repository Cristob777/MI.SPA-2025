"""Field mappings from Bsale API (camelCase) to database (snake_case)"""

# Common fields that appear in multiple entities
COMMON_FIELDS = {
    "id": "id",
    "href": "href",
    "state": "estado",
}

# Products mapping
PRODUCTS_MAPPING = {
    **COMMON_FIELDS,
    "name": "nombre",
    "description": "descripcion",
    "classification": "clasificacion",
    "ledgerAccount": "cuenta_contable",
    "costCenter": "centro_costo",
    "allowDecimal": "permite_decimal",
    "stockControl": "control_stock",
    "printDetail": "imprimir_detalle",
    "prestashopProductId": "prestashop_product_id",
    "presashopAttributeId": "prestashop_attribute_id",
    "product_type": "tipo_producto_id",  # From expanded nested object
}

# Variants mapping (contains SKU)
VARIANTS_MAPPING = {
    **COMMON_FIELDS,
    "code": "sku",  # THIS IS THE RECONCILIATION KEY
    "description": "descripcion",
    "unlimitedStock": "stock_ilimitado",
    "allowNegativeStock": "permite_stock_negativo",
    "barCode": "codigo_barra",
    "internalCode": "codigo_interno",
    "attribute1Value": "atributo1_valor",
    "attribute2Value": "atributo2_valor",
    "attribute3Value": "atributo3_valor",
    "product": "producto_id",  # From nested object
}

# Product Types (Categories) mapping
PRODUCT_TYPES_MAPPING = {
    **COMMON_FIELDS,
    "name": "nombre",
}

# Documents (invoices, sales, etc.) mapping
DOCUMENTS_MAPPING = {
    **COMMON_FIELDS,
    "number": "numero",
    "emissionDate": "fecha_emision",
    "expirationDate": "fecha_vencimiento",
    "generationDate": "fecha_generacion",
    "totalAmount": "monto_total",
    "netAmount": "monto_neto",
    "taxAmount": "monto_impuesto",
    "exemptAmount": "monto_exento",
    "notExemptAmount": "monto_no_exento",
    "urlPublicView": "url_vista_publica",
    "urlPdf": "url_pdf",
    "urlPublicViewOriginal": "url_vista_publica_original",
    "urlPdfOriginal": "url_pdf_original",
    "ted": "ted",
    "declareSii": "declarar_sii",
    "salesId": "id_venta",
    "informedSii": "informado_sii",
    "responseMsgSii": "respuesta_sii",
    "document_type": "tipo_documento_id",
    "office": "oficina_id",
    "client": "cliente_id",
}

# Document Details (line items) mapping
DOCUMENT_DETAILS_MAPPING = {
    **COMMON_FIELDS,
    "lineNumber": "numero_linea",
    "netUnitValue": "valor_unitario_neto",
    "quantity": "cantidad",
    "netAmount": "monto_neto",
    "totalAmount": "monto_total",
    "netDiscount": "descuento_neto",
    "totalDiscount": "descuento_total",
    "taxAmount": "monto_impuesto",
    "comment": "comentario",
    "variant": "variante_id",
    "document": "documento_id",
}

# Clients mapping
CLIENTS_MAPPING = {
    **COMMON_FIELDS,
    "firstName": "nombre",
    "lastName": "apellido",
    "code": "codigo",
    "company": "empresa",
    "note": "nota",
    "email": "email",
    "phone": "telefono",
    "activity": "actividad",
    "city": "ciudad",
    "municipality": "comuna",
    "address": "direccion",
    "companyOrPerson": "empresa_o_persona",
    "prestashopClienId": "prestashop_client_id",
}

# Offices mapping
OFFICES_MAPPING = {
    **COMMON_FIELDS,
    "name": "nombre",
    "description": "descripcion",
    "address": "direccion",
    "phone": "telefono",
    "cellPhone": "celular",
    "email": "email",
    "isVirtual": "es_virtual",
    "costCenter": "centro_costo",
}

# Stocks mapping
STOCKS_MAPPING = {
    "quantityAvailable": "cantidad_disponible",
    "quantityReserved": "cantidad_reservada",
    "quantityUnreserved": "cantidad_no_reservada",
    "variant": "variante_id",
    "office": "oficina_id",
}

# Payments mapping
PAYMENTS_MAPPING = {
    **COMMON_FIELDS,
    "recordDate": "fecha_registro",
    "amount": "monto",
    "document": "documento_id",
}

# Price Lists mapping
PRICE_LISTS_MAPPING = {
    **COMMON_FIELDS,
    "name": "nombre",
    "description": "descripcion",
}

def extract_nested_id(obj, key: str):
    """
    Extract ID from nested object
    Example: {"product": {"id": 123, "href": "..."}} -> 123
    """
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get("id")
    if isinstance(obj, (int, str)):
        return obj
    return None

def transform_record(record: dict, mapping: dict) -> dict:
    """
    Transform a single record from API format to database format

    Args:
        record: Raw record from Bsale API
        mapping: Field mapping dictionary

    Returns:
        Transformed record with snake_case keys
    """
    transformed = {}

    for api_key, db_key in mapping.items():
        value = record.get(api_key)

        # Handle nested objects (extract ID)
        if api_key in ["product", "variant", "document", "client", "office", "product_type", "document_type"]:
            value = extract_nested_id(value, api_key)

        transformed[db_key] = value

    return transformed

def get_mapping(entity: str) -> dict:
    """Get field mapping for an entity"""
    mappings = {
        "products": PRODUCTS_MAPPING,
        "variants": VARIANTS_MAPPING,
        "product_types": PRODUCT_TYPES_MAPPING,
        "documents": DOCUMENTS_MAPPING,
        "document_details": DOCUMENT_DETAILS_MAPPING,
        "clients": CLIENTS_MAPPING,
        "offices": OFFICES_MAPPING,
        "stocks": STOCKS_MAPPING,
        "payments": PAYMENTS_MAPPING,
        "price_lists": PRICE_LISTS_MAPPING,
    }
    return mappings.get(entity, {})
