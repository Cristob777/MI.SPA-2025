"""Data validation utilities"""
from typing import Dict, List, Any, Set
from dataclasses import dataclass
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

@dataclass
class ValidationResult:
    """Result of a validation check"""
    passed: bool
    total_records: int
    valid_records: int
    invalid_records: int
    orphan_ids: Set[int]
    orphan_percentage: float
    details: Dict[str, Any]

def validate_referential_integrity(
    child_records: List[Dict],
    parent_ids: Set[int],
    child_key: str,
    entity_name: str
) -> ValidationResult:
    """
    Validate that all foreign keys in child records exist in parent IDs

    Args:
        child_records: List of child entity records
        parent_ids: Set of valid parent IDs
        child_key: Name of foreign key field in child records
        entity_name: Name of entity being validated (for logging)

    Returns:
        ValidationResult with statistics
    """
    total = len(child_records)
    orphan_ids = set()

    for record in child_records:
        foreign_key = record.get(child_key)
        if foreign_key and foreign_key not in parent_ids:
            orphan_ids.add(foreign_key)

    valid = total - len([r for r in child_records if r.get(child_key) in orphan_ids])
    invalid = total - valid
    orphan_pct = (len(orphan_ids) / len(parent_ids) * 100) if parent_ids else 0

    passed = len(orphan_ids) == 0

    result = ValidationResult(
        passed=passed,
        total_records=total,
        valid_records=valid,
        invalid_records=invalid,
        orphan_ids=orphan_ids,
        orphan_percentage=orphan_pct,
        details={
            "entity": entity_name,
            "child_key": child_key,
            "parent_count": len(parent_ids)
        }
    )

    if not passed:
        logger.warning(
            f"Referential integrity check FAILED for {entity_name}: "
            f"{invalid}/{total} records have orphan {child_key}s "
            f"({orphan_pct:.2f}% orphan rate)"
        )
    else:
        logger.info(
            f"Referential integrity check PASSED for {entity_name}: "
            f"{valid}/{total} records valid"
        )

    return result

def validate_extraction_completeness(
    extracted_entities: Dict[str, List[Dict]],
    expected_entities: List[str]
) -> bool:
    """Validate that all expected entities were extracted"""
    missing = set(expected_entities) - set(extracted_entities.keys())

    if missing:
        logger.error(f"Missing entities from extraction: {missing}")
        return False

    for entity, records in extracted_entities.items():
        if not records:
            logger.warning(f"Entity {entity} has no records")

    logger.info(f"All {len(expected_entities)} entities present in extraction")
    return True

def validate_batch_consistency(
    extracted_entities: Dict[str, List[Dict]],
    batch_id: str
) -> bool:
    """Validate that all records have the same batch_id"""
    for entity_name, records in extracted_entities.items():
        for record in records:
            if record.get('batch_id') != batch_id:
                logger.error(
                    f"Batch ID mismatch in {entity_name}: "
                    f"expected {batch_id}, got {record.get('batch_id')}"
                )
                return False

    logger.info(f"All records have consistent batch_id: {batch_id}")
    return True
