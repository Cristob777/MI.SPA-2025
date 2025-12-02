#!/usr/bin/env python3
"""
Setup Supabase Schema

Executes SQL migration files to create Bronze, Silver, and Gold layer tables.

Note: This requires direct database access. For Supabase, you may need to:
1. Use the Supabase dashboard SQL editor
2. Use psql with connection string
3. Use Supabase CLI: supabase db push
"""
import os
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

console = Console()

def main():
    """Main entry point"""
    console.print(Panel.fit(
        "[bold blue]MISPA 2025 Schema Setup[/bold blue]\n"
        "This will create Bronze, Silver, and Gold layer tables",
        title="Supabase Schema"
    ))

    migrations_dir = Path("supabase/migrations")

    if not migrations_dir.exists():
        console.print("[bold red]Error:[/bold red] migrations directory not found")
        sys.exit(1)

    # List migration files
    migration_files = sorted(migrations_dir.glob("*.sql"))

    if not migration_files:
        console.print("[bold yellow]Warning:[/bold yellow] No migration files found")
        sys.exit(1)

    console.print("\n[bold]Migration files found:[/bold]")
    for i, filepath in enumerate(migration_files, 1):
        console.print(f"  {i}. {filepath.name}")

    console.print("\n[bold yellow]Setup Instructions:[/bold yellow]\n")

    console.print("Option 1: Use Supabase Dashboard")
    console.print("  1. Go to your Supabase project dashboard")
    console.print("  2. Navigate to SQL Editor")
    console.print("  3. Copy and execute each migration file in order:\n")

    for filepath in migration_files:
        console.print(f"     - {filepath}")

    console.print("\nOption 2: Use psql")
    console.print("  1. Get your database connection string from Supabase")
    console.print("  2. Run:\n")

    for filepath in migration_files:
        console.print(f"     psql <connection_string> -f {filepath}")

    console.print("\nOption 3: Use Supabase CLI")
    console.print("  1. Install Supabase CLI: https://supabase.com/docs/guides/cli")
    console.print("  2. Run: supabase db push\n")

    console.print("[bold green]Migration files are ready in:[/bold green]")
    console.print(f"  {migrations_dir.absolute()}\n")

if __name__ == "__main__":
    main()
