#!/usr/bin/env python3
"""
MISPA 2025 - Main Extraction Runner

Performs atomic extraction from Bsale API and loads to Supabase data warehouse.

Usage:
    python run_extraction.py --validate
    python run_extraction.py --entities products,variants,stocks --dry-run
    python run_extraction.py --batch-id abc123 --transform-only
"""
import argparse
import sys
import os
from datetime import datetime
from typing import Optional, List
from dotenv import load_dotenv

from src.extractors.bsale_extractor import BsaleExtractor
from src.database.supabase_client import SupabaseClient
from src.transformers.bronze_to_silver import BronzeToSilverTransformer
from src.transformers.silver_to_gold import SilverToGoldTransformer
from src.utils.logger import setup_logger
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

load_dotenv()

logger = setup_logger(__name__)
console = Console()

def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="MISPA 2025 - Atomic Bsale Data Extraction"
    )

    parser.add_argument(
        "--token",
        type=str,
        default=os.getenv("BSALE_TOKEN"),
        help="Bsale API token (defaults to env var)"
    )

    parser.add_argument(
        "--entities",
        type=str,
        help="Comma-separated list of entities to extract (default: all)"
    )

    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate referential integrity after extraction"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Extract data but don't load to database"
    )

    parser.add_argument(
        "--skip-transform",
        action="store_true",
        help="Skip transformation to Silver and Gold layers"
    )

    parser.add_argument(
        "--transform-only",
        action="store_true",
        help="Only run transformations (skip extraction)"
    )

    parser.add_argument(
        "--batch-id",
        type=str,
        help="Batch ID for transform-only mode"
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Number of records per API call (max 50)"
    )

    return parser.parse_args()

def print_extraction_summary(metadata, stats):
    """Print extraction summary with rich formatting"""
    console.print("\n")
    console.print(Panel.fit(
        f"[bold green]EXTRACTION COMPLETE[/bold green]\n"
        f"Batch ID: [cyan]{metadata.batch_id}[/cyan]\n"
        f"Duration: [yellow]{metadata.duration_seconds:.2f}s[/yellow]\n"
        f"Total Records: [magenta]{metadata.total_records}[/magenta]",
        title="Summary"
    ))

    # Entity breakdown table
    table = Table(title="Entity Breakdown")
    table.add_column("Entity", style="cyan")
    table.add_column("Records", justify="right", style="magenta")

    for entity, data in stats['entities'].items():
        table.add_row(entity, str(data['count']))

    console.print(table)

def print_transformation_summary(bronze_results, silver_results, gold_results):
    """Print transformation summary"""
    console.print("\n")
    console.print(Panel.fit(
        "[bold green]TRANSFORMATION COMPLETE[/bold green]",
        title="Bronze → Silver → Gold"
    ))

    # Create table
    table = Table(title="Transformation Results")
    table.add_column("Layer", style="cyan")
    table.add_column("Entity/Table", style="yellow")
    table.add_column("Records", justify="right", style="magenta")

    for entity, count in bronze_results.items():
        table.add_row("Bronze → Silver", entity, str(count))

    for table_name, count in gold_results.items():
        table.add_row("Silver → Gold", table_name, str(count))

    console.print(table)

def run_extraction(args):
    """Run the extraction process"""
    console.print(Panel.fit(
        "[bold blue]MISPA 2025 - Atomic Bsale Extraction[/bold blue]\n"
        "Extracting with consistent batch_id to prevent orphan IDs",
        title="Starting"
    ))

    # Validate token
    if not args.token:
        console.print("[bold red]Error:[/bold red] BSALE_TOKEN not set", style="red")
        sys.exit(1)

    # Parse entities
    entities = None
    if args.entities:
        entities = [e.strip() for e in args.entities.split(',')]
        console.print(f"Extracting entities: {', '.join(entities)}")

    # Initialize extractor
    extractor = BsaleExtractor(
        api_token=args.token,
        batch_size=args.batch_size
    )

    # Perform atomic extraction
    with console.status("[bold green]Extracting from Bsale API..."):
        try:
            extracted_data, metadata = extractor.extract_atomic(
                entities=entities,
                validate=args.validate
            )
        except Exception as e:
            console.print(f"[bold red]Extraction failed:[/bold red] {e}")
            logger.error(f"Extraction failed: {e}", exc_info=True)
            sys.exit(1)

    # Get stats
    stats = extractor.get_extraction_stats(extracted_data)

    # Print summary
    print_extraction_summary(metadata, stats)

    # Stop here if dry run
    if args.dry_run:
        console.print("\n[yellow]Dry run mode - skipping database load[/yellow]")
        return metadata.batch_id

    # Load to Bronze layer
    console.print("\n[bold]Loading to Bronze layer...[/bold]")
    db = SupabaseClient()

    with console.status("[bold green]Loading to Supabase..."):
        try:
            # Save metadata
            db.insert_records("extraction_metadata", [vars(metadata)])

            # Load each entity to bronze tables
            for entity, records in extracted_data.items():
                table_name = f"bronze_{entity}"
                count = db.insert_records(table_name, records)
                console.print(f"  ✓ {entity}: {count} records")

        except Exception as e:
            console.print(f"[bold red]Database load failed:[/bold red] {e}")
            logger.error(f"Database load failed: {e}", exc_info=True)
            sys.exit(1)

    console.print("[bold green]✓ Bronze layer loaded successfully[/bold green]")

    return metadata.batch_id

def run_transformations(batch_id: str):
    """Run Bronze -> Silver -> Gold transformations"""
    console.print("\n[bold]Starting transformations...[/bold]")

    db = SupabaseClient()

    # Bronze -> Silver
    with console.status("[bold green]Transforming Bronze → Silver..."):
        bronze_transformer = BronzeToSilverTransformer(db)
        bronze_results = bronze_transformer.transform_all(batch_id)

    console.print("[bold green]✓ Silver layer created[/bold green]")

    # Silver -> Gold
    with console.status("[bold green]Transforming Silver → Gold..."):
        silver_transformer = SilverToGoldTransformer(db)
        gold_results = silver_transformer.transform_all(batch_id)

    console.print("[bold green]✓ Gold layer created[/bold green]")

    # Print summary
    print_transformation_summary(bronze_results, {}, gold_results)

def main():
    """Main entry point"""
    args = parse_args()

    try:
        if args.transform_only:
            # Transform only mode
            if not args.batch_id:
                console.print("[bold red]Error:[/bold red] --batch-id required for --transform-only")
                sys.exit(1)

            console.print(f"Running transformations for batch: {args.batch_id}")
            run_transformations(args.batch_id)

        else:
            # Full extraction + transform
            batch_id = run_extraction(args)

            if not args.skip_transform and not args.dry_run:
                run_transformations(batch_id)

        console.print("\n[bold green]✓ All operations completed successfully![/bold green]\n")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Fatal error:[/bold red] {e}")
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
