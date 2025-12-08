#!/usr/bin/env python3
"""
Analiza tu Supabase actual y detecta orphan IDs

Ejecuta esto en tu máquina local:
python scripts/analizar_supabase_actual.py
"""
import os
import sys
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import requests

load_dotenv()

console = Console()

def main():
    console.print(Panel.fit(
        "[bold blue]Análisis de Sistema Actual en Supabase[/bold blue]",
        title="MISPA 2025"
    ))

    url = os.getenv('SUPABASE_URL')
    key = os.getenv('SUPABASE_SERVICE_KEY')

    if not url or not key:
        console.print("[red]Error: Configura SUPABASE_URL y SUPABASE_SERVICE_KEY en .env[/red]")
        sys.exit(1)

    headers = {
        'apikey': key,
        'Authorization': f'Bearer {key}',
        'Prefer': 'count=exact'
    }

    # 1. Análisis de tablas existentes
    console.print("\n[bold yellow]1. Tablas Existentes[/bold yellow]\n")

    tables = [
        'productos', 'variantes', 'clientes', 'documentos',
        'documentos_detalle', 'inventario', 'oficinas', 'pagos',
        'catalogo_web', 'fact_ventas_completa'
    ]

    table = Table(title="Contenido de Tablas")
    table.add_column("Tabla", style="cyan")
    table.add_column("Registros", justify="right", style="magenta")

    stats = {}

    for table_name in tables:
        try:
            response = requests.get(
                f'{url}/rest/v1/{table_name}?select=id&limit=0',
                headers=headers,
                timeout=10
            )
            if response.status_code == 200:
                count = response.headers.get('content-range', '').split('/')[-1]
                stats[table_name] = int(count) if count.isdigit() else 0
                table.add_row(table_name, f'{stats[table_name]:,}')
        except:
            stats[table_name] = 0
            table.add_row(table_name, "Error")

    console.print(table)

    # 2. Detección de Orphan IDs
    console.print("\n[bold yellow]2. Detección de Orphan IDs[/bold yellow]\n")

    orphan_checks = []

    # Check 1: variantes -> productos
    try:
        # Get all product IDs
        response = requests.get(
            f'{url}/rest/v1/productos?select=id',
            headers=headers,
            timeout=30
        )
        product_ids = {p['id'] for p in response.json()}

        # Get variants with their product_id
        response = requests.get(
            f'{url}/rest/v1/variantes?select=id,producto_id',
            headers=headers,
            timeout=30
        )
        variants = response.json()

        orphan_variants = [v for v in variants if v.get('producto_id') not in product_ids]
        orphan_pct = len(orphan_variants) / len(variants) * 100 if variants else 0

        orphan_checks.append({
            'check': 'variantes → productos',
            'total': len(variants),
            'orphans': len(orphan_variants),
            'pct': orphan_pct,
            'passed': len(orphan_variants) == 0
        })
    except Exception as e:
        console.print(f"[yellow]Error verificando variantes: {e}[/yellow]")

    # Check 2: documentos_detalle -> variantes
    try:
        response = requests.get(
            f'{url}/rest/v1/variantes?select=id',
            headers=headers,
            timeout=30
        )
        variant_ids = {v['id'] for v in response.json()}

        response = requests.get(
            f'{url}/rest/v1/documentos_detalle?select=id,variant_id',
            headers=headers,
            timeout=30
        )
        details = response.json()

        orphan_details = [d for d in details if d.get('variant_id') not in variant_ids]
        orphan_pct = len(orphan_details) / len(details) * 100 if details else 0

        orphan_checks.append({
            'check': 'documentos_detalle → variantes',
            'total': len(details),
            'orphans': len(orphan_details),
            'pct': orphan_pct,
            'passed': len(orphan_details) == 0
        })
    except Exception as e:
        console.print(f"[yellow]Error verificando documentos_detalle: {e}[/yellow]")

    # Display orphan results
    table = Table(title="Validación de Integridad Referencial")
    table.add_column("Check", style="cyan")
    table.add_column("Total", justify="right", style="yellow")
    table.add_column("Orphans", justify="right", style="red")
    table.add_column("% Orphan", justify="right", style="red")
    table.add_column("Status", style="green")

    for check in orphan_checks:
        status = "✓ PASS" if check['passed'] else "✗ FAIL"
        status_style = "green" if check['passed'] else "red"
        table.add_row(
            check['check'],
            str(check['total']),
            str(check['orphans']),
            f"{check['pct']:.1f}%",
            f"[{status_style}]{status}[/{status_style}]"
        )

    console.print(table)

    # 3. Resumen
    console.print("\n[bold yellow]3. Resumen[/bold yellow]\n")

    total_records = sum(stats.values())
    total_orphans = sum(c['orphans'] for c in orphan_checks)

    if total_orphans == 0:
        console.print("[bold green]✅ TU SISTEMA NO TIENE ORPHAN IDs[/bold green]")
        console.print("   El sistema actual está funcionando correctamente\n")
    else:
        console.print(f"[bold red]⚠️  DETECTADOS {total_orphans} ORPHAN IDs[/bold red]")
        console.print("   Esto puede causar problemas en consultas y reportes\n")
        console.print("[cyan]Solución: Usar el extractor atómico de MISPA 2025[/cyan]\n")

    console.print(f"Total de registros: {total_records:,}")

if __name__ == "__main__":
    main()
