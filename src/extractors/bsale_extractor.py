"""
Atomic Bsale API Extractor

Critical: All entities are extracted with the same batch_id and timestamp
to guarantee referential integrity and prevent orphan IDs.
"""
import requests
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
from uuid import uuid4
from dataclasses import dataclass, asdict
from tenacity import retry, stop_after_attempt, wait_exponential

from src.extractors.field_mappings import transform_record, get_mapping
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

@dataclass
class ExtractionMetadata:
    """Metadata for an extraction batch"""
    batch_id: str
    extraction_timestamp: str
    entities_extracted: List[str]
    total_records: int
    duration_seconds: float
    success: bool
    error_message: Optional[str] = None

@dataclass
class EntityExtraction:
    """Results from extracting a single entity"""
    entity_name: str
    total_count: int
    records: List[Dict[str, Any]]
    api_calls: int
    duration_seconds: float

class BsaleExtractor:
    """
    Atomic extractor for Bsale API

    Ensures all entities are extracted with the same batch_id to maintain
    referential integrity.
    """

    # Bsale API endpoints with expansion parameters
    ENDPOINTS = {
        "products": {"path": "/products.json", "expand": ["product_type"]},
        "variants": {"path": "/variants.json", "expand": ["product"]},
        "product_types": {"path": "/product_types.json", "expand": []},
        "documents": {"path": "/documents.json", "expand": ["document_type", "office", "client", "details"]},
        "clients": {"path": "/clients.json", "expand": []},
        "offices": {"path": "/offices.json", "expand": []},
        "stocks": {"path": "/stocks.json", "expand": []},
        "payments": {"path": "/payments.json", "expand": []},
        "price_lists": {"path": "/price_lists.json", "expand": []},
    }

    def __init__(self, api_token: str, base_url: str = "https://api.bsale.io/v1", batch_size: int = 50):
        """
        Initialize Bsale extractor

        Args:
            api_token: Bsale API access token
            base_url: Base URL for Bsale API
            batch_size: Number of records per API call (max 50)
        """
        self.api_token = api_token
        self.base_url = base_url.rstrip('/')
        self.batch_size = min(batch_size, 50)  # Bsale max is 50
        self.session = requests.Session()
        self.session.headers.update({
            "access_token": self.api_token,
            "Content-Type": "application/json"
        })

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, url: str, params: dict) -> dict:
        """Make API request with retry logic"""
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {url} - {e}")
            raise

    def _get_total_count(self, entity: str) -> int:
        """Get total count of records for an entity"""
        endpoint_info = self.ENDPOINTS[entity]
        count_url = f"{self.base_url}{endpoint_info['path'].replace('.json', '/count.json')}"

        try:
            data = self._make_request(count_url, {})
            return data.get('count', 0)
        except Exception as e:
            logger.warning(f"Could not get count for {entity}: {e}")
            return 0

    def _extract_entity(self, entity: str, batch_id: str, extraction_timestamp: str) -> EntityExtraction:
        """
        Extract all records for a single entity

        Args:
            entity: Entity name (e.g., 'products', 'variants')
            batch_id: Unique batch identifier
            extraction_timestamp: ISO timestamp for this extraction

        Returns:
            EntityExtraction with all records
        """
        start_time = time.time()
        endpoint_info = self.ENDPOINTS[entity]
        url = f"{self.base_url}{endpoint_info['path']}"

        # Get total count
        total_count = self._get_total_count(entity)
        logger.info(f"Extracting {entity}: {total_count} records")

        all_records = []
        offset = 0
        api_calls = 0

        while True:
            params = {
                "limit": self.batch_size,
                "offset": offset
            }

            # Add expand parameters if specified
            if endpoint_info['expand']:
                params['expand'] = ','.join(endpoint_info['expand'])

            try:
                data = self._make_request(url, params)
                api_calls += 1

                # Extract items based on response structure
                items = data.get('items', [])
                if not items:
                    items = data if isinstance(data, list) else []

                if not items:
                    break

                # Transform each record and add metadata
                mapping = get_mapping(entity)
                for item in items:
                    transformed = transform_record(item, mapping)
                    transformed['batch_id'] = batch_id
                    transformed['extraction_timestamp'] = extraction_timestamp
                    all_records.append(transformed)

                logger.debug(f"{entity}: Extracted {len(items)} records (offset {offset})")

                # Check if we've reached the end
                if len(items) < self.batch_size:
                    break

                offset += self.batch_size

                # Rate limiting: small delay between requests
                time.sleep(0.1)

            except Exception as e:
                logger.error(f"Error extracting {entity} at offset {offset}: {e}")
                raise

        duration = time.time() - start_time
        logger.info(
            f"Completed {entity}: {len(all_records)} records in {duration:.2f}s "
            f"({api_calls} API calls)"
        )

        return EntityExtraction(
            entity_name=entity,
            total_count=len(all_records),
            records=all_records,
            api_calls=api_calls,
            duration_seconds=duration
        )

    def extract_atomic(
        self,
        entities: Optional[List[str]] = None,
        validate: bool = True
    ) -> tuple[Dict[str, List[Dict]], ExtractionMetadata]:
        """
        Perform atomic extraction of all specified entities

        This is the CRITICAL method that prevents orphan IDs by ensuring
        all entities are extracted with the same batch_id.

        Args:
            entities: List of entity names to extract (None = all)
            validate: Whether to validate referential integrity

        Returns:
            Tuple of (extracted_data, metadata)
        """
        batch_id = str(uuid4())
        extraction_timestamp = datetime.utcnow().isoformat()
        start_time = time.time()

        # Default to all entities if none specified
        if entities is None:
            entities = list(self.ENDPOINTS.keys())

        logger.info(f"Starting ATOMIC extraction | Batch ID: {batch_id}")
        logger.info(f"Entities: {', '.join(entities)}")

        extracted_data = {}
        entity_results = []

        try:
            # Extract all entities with the same batch_id
            for entity in entities:
                result = self._extract_entity(entity, batch_id, extraction_timestamp)
                extracted_data[entity] = result.records
                entity_results.append(result)

            total_records = sum(len(records) for records in extracted_data.values())
            duration = time.time() - start_time

            logger.info(
                f"ATOMIC extraction completed: {total_records} total records "
                f"in {duration:.2f}s"
            )

            # Validate referential integrity if requested
            if validate:
                self._validate_extraction(extracted_data)

            metadata = ExtractionMetadata(
                batch_id=batch_id,
                extraction_timestamp=extraction_timestamp,
                entities_extracted=entities,
                total_records=total_records,
                duration_seconds=duration,
                success=True
            )

            return extracted_data, metadata

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"ATOMIC extraction FAILED: {e}")

            metadata = ExtractionMetadata(
                batch_id=batch_id,
                extraction_timestamp=extraction_timestamp,
                entities_extracted=entities,
                total_records=0,
                duration_seconds=duration,
                success=False,
                error_message=str(e)
            )

            raise

    def _validate_extraction(self, extracted_data: Dict[str, List[Dict]]):
        """
        Validate referential integrity within extracted data

        This catches issues BEFORE loading to database
        """
        from src.utils.validators import validate_referential_integrity

        logger.info("Validating referential integrity...")

        validations = []

        # Validate variants -> products
        if "variants" in extracted_data and "products" in extracted_data:
            product_ids = {p['id'] for p in extracted_data['products']}
            result = validate_referential_integrity(
                extracted_data['variants'],
                product_ids,
                'producto_id',
                'variants'
            )
            validations.append(result)

        # Validate stocks -> variants
        if "stocks" in extracted_data and "variants" in extracted_data:
            variant_ids = {v['id'] for v in extracted_data['variants']}
            result = validate_referential_integrity(
                extracted_data['stocks'],
                variant_ids,
                'variante_id',
                'stocks'
            )
            validations.append(result)

        # Validate stocks -> offices
        if "stocks" in extracted_data and "offices" in extracted_data:
            office_ids = {o['id'] for o in extracted_data['offices']}
            result = validate_referential_integrity(
                extracted_data['stocks'],
                office_ids,
                'oficina_id',
                'stocks'
            )
            validations.append(result)

        # Validate documents -> clients
        if "documents" in extracted_data and "clients" in extracted_data:
            client_ids = {c['id'] for c in extracted_data['clients']}
            result = validate_referential_integrity(
                extracted_data['documents'],
                client_ids,
                'cliente_id',
                'documents'
            )
            validations.append(result)

        # Check if all validations passed
        all_passed = all(v.passed for v in validations)

        if not all_passed:
            failed = [v for v in validations if not v.passed]
            logger.error(f"Referential integrity validation FAILED: {len(failed)} checks failed")
            for v in failed:
                logger.error(
                    f"  - {v.details['entity']}: {v.invalid_records}/{v.total_records} "
                    f"invalid ({v.orphan_percentage:.2f}% orphan rate)"
                )
            raise ValueError("Referential integrity validation failed")

        logger.info(f"All {len(validations)} referential integrity checks PASSED ✓")

    def get_extraction_stats(self, extracted_data: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Get statistics about an extraction"""
        stats = {
            "entities": {},
            "total_records": 0
        }

        for entity, records in extracted_data.items():
            stats["entities"][entity] = {
                "count": len(records),
                "has_data": len(records) > 0
            }
            stats["total_records"] += len(records)

        return stats
