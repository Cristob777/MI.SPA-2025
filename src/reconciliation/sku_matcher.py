"""
SKU Reconciliation Logic

Matches Bsale variants (via SKU) with WooCommerce products to create
the unified product dimension.
"""
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass

from src.utils.logger import setup_logger

logger = setup_logger(__name__)

@dataclass
class ReconciliationResult:
    """Result of SKU reconciliation"""
    total_bsale: int
    total_woocommerce: int
    matched: int
    unmatched_bsale: int
    unmatched_woocommerce: int
    match_rate: float
    matches: List[Dict[str, Any]]

class SKUMatcher:
    """
    Reconciles Bsale variants with WooCommerce products using SKU

    Key principles:
    1. SKU is stored in bronze_variants.sku (from Bsale variants.code)
    2. WooCommerce products have a matching SKU field
    3. Matching is case-insensitive and whitespace-normalized
    """

    @staticmethod
    def normalize_sku(sku: Optional[str]) -> str:
        """Normalize SKU for matching"""
        if not sku:
            return ""
        return str(sku).strip().upper()

    def match_skus(
        self,
        bsale_variants: List[Dict[str, Any]],
        woocommerce_products: List[Dict[str, Any]]
    ) -> ReconciliationResult:
        """
        Match Bsale variants with WooCommerce products by SKU

        Args:
            bsale_variants: List of variants from Bsale (must have 'sku' field)
            woocommerce_products: List of products from WooCommerce (must have 'sku' field)

        Returns:
            ReconciliationResult with match statistics
        """
        logger.info(
            f"Starting SKU reconciliation: {len(bsale_variants)} Bsale variants, "
            f"{len(woocommerce_products)} WooCommerce products"
        )

        # Build lookup dictionary from WooCommerce (normalized SKU -> product)
        woo_by_sku = {}
        for product in woocommerce_products:
            sku = self.normalize_sku(product.get('sku'))
            if sku:
                woo_by_sku[sku] = product

        # Match Bsale variants
        matches = []
        unmatched_bsale_skus = set()

        for variant in bsale_variants:
            bsale_sku = self.normalize_sku(variant.get('sku'))

            if not bsale_sku:
                logger.warning(f"Bsale variant {variant.get('id')} has no SKU")
                unmatched_bsale_skus.add(variant.get('id'))
                continue

            woo_product = woo_by_sku.get(bsale_sku)

            if woo_product:
                # Match found!
                match = {
                    'variant_id': variant.get('id'),
                    'sku': variant.get('sku'),
                    'producto_id': variant.get('producto_id'),

                    # Bsale data
                    'nombre_bsale': variant.get('descripcion'),
                    'descripcion_bsale': variant.get('descripcion'),
                    'codigo_barra': variant.get('codigo_barra'),
                    'stock_ilimitado': variant.get('stock_ilimitado'),

                    # WooCommerce data
                    'nombre_web': woo_product.get('name'),
                    'categoria_web': woo_product.get('category'),
                    'subcategoria_web': woo_product.get('subcategory'),
                    'marca_web': woo_product.get('brand'),
                    'descripcion_web': woo_product.get('description'),
                    'brand_id': woo_product.get('brand_id', 'unknown'),

                    'reconciled': True,
                }
                matches.append(match)
            else:
                unmatched_bsale_skus.add(bsale_sku)

        # Calculate unmatched WooCommerce
        matched_woo_skus = {self.normalize_sku(m['sku']) for m in matches}
        unmatched_woo_skus = set(woo_by_sku.keys()) - matched_woo_skus

        match_rate = (len(matches) / len(bsale_variants) * 100) if bsale_variants else 0

        result = ReconciliationResult(
            total_bsale=len(bsale_variants),
            total_woocommerce=len(woocommerce_products),
            matched=len(matches),
            unmatched_bsale=len(unmatched_bsale_skus),
            unmatched_woocommerce=len(unmatched_woo_skus),
            match_rate=match_rate,
            matches=matches
        )

        logger.info(
            f"SKU Reconciliation complete: {result.matched}/{result.total_bsale} "
            f"matched ({result.match_rate:.1f}%)"
        )

        if result.unmatched_bsale > 0:
            logger.warning(f"{result.unmatched_bsale} Bsale variants have no WooCommerce match")

        if result.unmatched_woocommerce > 0:
            logger.warning(f"{result.unmatched_woocommerce} WooCommerce products have no Bsale match")

        return result

    def create_unmatched_entries(
        self,
        bsale_variants: List[Dict[str, Any]],
        matched_skus: set
    ) -> List[Dict[str, Any]]:
        """
        Create entries for Bsale variants that don't match WooCommerce

        These still need to be in dim_productos_unificada but with
        reconciled=False and no web data
        """
        unmatched = []

        for variant in bsale_variants:
            sku = self.normalize_sku(variant.get('sku'))

            if sku not in matched_skus:
                entry = {
                    'variant_id': variant.get('id'),
                    'sku': variant.get('sku'),
                    'producto_id': variant.get('producto_id'),

                    # Bsale data only
                    'nombre_bsale': variant.get('descripcion'),
                    'descripcion_bsale': variant.get('descripcion'),
                    'codigo_barra': variant.get('codigo_barra'),
                    'stock_ilimitado': variant.get('stock_ilimitado'),

                    # No WooCommerce data
                    'nombre_web': None,
                    'categoria_web': None,
                    'subcategoria_web': None,
                    'marca_web': None,
                    'descripcion_web': None,
                    'brand_id': 'unknown',

                    'reconciled': False,
                }
                unmatched.append(entry)

        return unmatched

    def infer_brand_from_category(self, category: Optional[str]) -> str:
        """
        Infer brand_id from WooCommerce category

        BlueFishing categories: Señuelos, Carretes, Cañas, Vestimenta, Anzuelos, Lineas
        EpicBike categories: MTB, Carretera, Repuestos, Rodamientos
        """
        if not category:
            return 'unknown'

        category_lower = category.lower()

        # BlueFishing categories
        bluefishing_keywords = [
            'señuelo', 'carrete', 'caña', 'vestimenta', 'anzuelo', 'linea',
            'jig', 'spinning', 'baitcasting', 'jigging', 'pesca', 'fishing'
        ]

        # EpicBike categories
        epicbike_keywords = [
            'mtb', 'carretera', 'bicicleta', 'bike', 'rodamiento',
            'lynx', 'ultralight', 'aerolight', 'repuesto'
        ]

        for keyword in bluefishing_keywords:
            if keyword in category_lower:
                return 'bluefishing'

        for keyword in epicbike_keywords:
            if keyword in category_lower:
                return 'epicbike'

        return 'unknown'

    def infer_brand_from_product_name(self, name: Optional[str]) -> str:
        """Infer brand from product name"""
        if not name:
            return 'unknown'

        name_lower = name.lower()

        # BlueFishing brands
        bluefishing_brands = [
            'badfish', 'varivas', 'tsurinoya', 'sakana', 'apia', 'bkk', 'meiho'
        ]

        # EpicBike brands
        epicbike_brands = [
            'bh', 'limar', 'isb'
        ]

        for brand in bluefishing_brands:
            if brand in name_lower:
                return 'bluefishing'

        for brand in epicbike_brands:
            if brand in name_lower:
                return 'epicbike'

        return 'unknown'

def reconcile_products(
    bsale_variants: List[Dict[str, Any]],
    woocommerce_products: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], ReconciliationResult]:
    """
    Main reconciliation function

    Returns:
        Tuple of (unified_products, reconciliation_result)
    """
    matcher = SKUMatcher()

    # Perform matching
    result = matcher.match_skus(bsale_variants, woocommerce_products)

    # Create entries for unmatched Bsale variants
    matched_skus = {matcher.normalize_sku(m['sku']) for m in result.matches}
    unmatched_entries = matcher.create_unmatched_entries(bsale_variants, matched_skus)

    # Combine matched and unmatched
    unified_products = result.matches + unmatched_entries

    # Infer brand_id for unknown brands
    for product in unified_products:
        if product['brand_id'] == 'unknown':
            # Try category first
            brand = matcher.infer_brand_from_category(product.get('categoria_web'))
            if brand == 'unknown':
                # Try product name
                brand = matcher.infer_brand_from_product_name(
                    product.get('nombre_web') or product.get('nombre_bsale')
                )
            product['brand_id'] = brand

    logger.info(f"Created {len(unified_products)} unified product entries")

    return unified_products, result
