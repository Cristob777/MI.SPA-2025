#!/usr/bin/env python3
"""
Test Bsale API Connection

Quick script to verify Bsale API credentials and connectivity.
"""
import os
import sys
import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

load_dotenv()

console = Console()

def test_connection():
    """Test Bsale API connection"""
    token = os.getenv("BSALE_TOKEN")
    base_url = os.getenv("BSALE_BASE_URL", "https://api.bsale.io/v1")

    if not token:
        console.print("[bold red]Error:[/bold red] BSALE_TOKEN not set in .env file")
        return False

    console.print(Panel.fit(
        "[bold blue]Testing Bsale API Connection[/bold blue]",
        title="MISPA 2025"
    ))

    console.print(f"Base URL: [cyan]{base_url}[/cyan]")
    console.print(f"Token: [cyan]{token[:20]}...[/cyan]\n")

    # Test endpoints
    endpoints = [
        ("Products Count", f"{base_url}/products/count.json"),
        ("Variants Count", f"{base_url}/variants/count.json"),
        ("Clients Count", f"{base_url}/clients/count.json"),
        ("Documents Count", f"{base_url}/documents/count.json"),
        ("Offices Count", f"{base_url}/offices/count.json"),
    ]

    headers = {
        "access_token": token,
        "Content-Type": "application/json"
    }

    # Results table
    table = Table(title="API Endpoint Tests")
    table.add_column("Endpoint", style="cyan")
    table.add_column("Status", style="magenta")
    table.add_column("Count", justify="right", style="yellow")

    all_success = True

    with console.status("[bold green]Testing endpoints..."):
        for name, url in endpoints:
            try:
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()

                data = response.json()
                count = data.get('count', 'N/A')

                table.add_row(name, "✓ Success", str(count))

            except requests.exceptions.RequestException as e:
                table.add_row(name, "✗ Failed", str(e)[:50])
                all_success = False

    console.print(table)

    # Summary
    if all_success:
        console.print("\n[bold green]✓ All tests passed![/bold green]")
        console.print("Bsale API is accessible and credentials are valid.\n")
        return True
    else:
        console.print("\n[bold red]✗ Some tests failed[/bold red]")
        console.print("Check your credentials and network connection.\n")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
