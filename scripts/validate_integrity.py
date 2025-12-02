#!/usr/bin/env python3
"""
Validate Referential Integrity

Checks for orphan IDs in the database to ensure atomic extraction worked correctly.
"""
import sys
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.database.supabase_client import get_supabase_client

load_dotenv()

console = Console()

def validate_integrity(batch_id: str = None):
    """Validate referential integrity in Bronze layer"""
    console.print(Panel.fit(
        "[bold blue]Referential Integrity Validation[/bold blue]",
        title="MISPA 2025"
    ))

    db = get_supabase_client()

    # Get batch to validate
    if batch_id:
        batch = db.get_batch_info(batch_id)
        if not batch:
            console.print(f"[bold red]Error:[/bold red] Batch {batch_id} not found")
            sys.exit(1)
    else:
        batch = db.get_latest_batch()
        if not batch:
            console.print("[bold red]Error:[/bold red] No batches found")
            sys.exit(1)
        batch_id = batch['batch_id']

    console.print(f"Validating batch: [cyan]{batch_id}[/cyan]\n")

    # Validation checks
    checks = []

    # 1. Variants -> Products
    console.print("Checking variants → products...")
    variants = db.query("bronze_variants", select="producto_id", filters={"batch_id": batch_id})
    products = db.query("bronze_products", select="id", filters={"batch_id": batch_id})
    product_ids = {p['id'] for p in products}

    orphan_variants = [v for v in variants if v['producto_id'] not in product_ids]
    checks.append({
        "check": "Variants → Products",
        "total": len(variants),
        "orphans": len(orphan_variants),
        "orphan_rate": len(orphan_variants) / len(variants) * 100 if variants else 0
    })

    # 2. Stocks -> Variants
    console.print("Checking stocks → variants...")
    stocks = db.query("bronze_stocks", select="variante_id", filters={"batch_id": batch_id})
    variant_ids = {v['id'] for v in variants}

    orphan_stocks = [s for s in stocks if s['variante_id'] not in variant_ids]
    checks.append({
        "check": "Stocks → Variants",
        "total": len(stocks),
        "orphans": len(orphan_stocks),
        "orphan_rate": len(orphan_stocks) / len(stocks) * 100 if stocks else 0
    })

    # 3. Stocks -> Offices
    console.print("Checking stocks → offices...")
    offices = db.query("bronze_offices", select="id", filters={"batch_id": batch_id})
    office_ids = {o['id'] for o in offices}

    orphan_stocks_office = [s for s in stocks if s.get('oficina_id') not in office_ids]
    checks.append({
        "check": "Stocks → Offices",
        "total": len(stocks),
        "orphans": len(orphan_stocks_office),
        "orphan_rate": len(orphan_stocks_office) / len(stocks) * 100 if stocks else 0
    })

    # 4. Documents -> Clients
    console.print("Checking documents → clients...")
    documents = db.query("bronze_documents", select="cliente_id", filters={"batch_id": batch_id})
    clients = db.query("bronze_clients", select="id", filters={"batch_id": batch_id})
    client_ids = {c['id'] for c in clients}

    orphan_docs = [d for d in documents if d.get('cliente_id') and d['cliente_id'] not in client_ids]
    checks.append({
        "check": "Documents → Clients",
        "total": len(documents),
        "orphans": len(orphan_docs),
        "orphan_rate": len(orphan_docs) / len(documents) * 100 if documents else 0
    })

    # Print results
    console.print()
    table = Table(title="Validation Results")
    table.add_column("Check", style="cyan")
    table.add_column("Total Records", justify="right", style="magenta")
    table.add_column("Orphans", justify="right", style="yellow")
    table.add_column("Orphan Rate", justify="right", style="red")

    all_passed = True

    for check in checks:
        orphan_rate_str = f"{check['orphan_rate']:.2f}%"

        if check['orphans'] > 0:
            all_passed = False
            orphan_rate_str = f"[bold red]{orphan_rate_str}[/bold red]"

        table.add_row(
            check['check'],
            str(check['total']),
            str(check['orphans']),
            orphan_rate_str
        )

    console.print(table)

    # Summary
    console.print()
    if all_passed:
        console.print("[bold green]✓ All integrity checks PASSED[/bold green]")
        console.print("No orphan IDs found - atomic extraction was successful!\n")
        return True
    else:
        console.print("[bold red]✗ Integrity checks FAILED[/bold red]")
        console.print("Orphan IDs detected - check extraction process\n")
        return False

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate referential integrity")
    parser.add_argument("--batch-id", type=str, help="Specific batch to validate")

    args = parser.parse_args()

    success = validate_integrity(args.batch_id)
    sys.exit(0 if success else 1)
