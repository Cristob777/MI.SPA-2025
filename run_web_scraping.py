#!/usr/bin/env python3
"""
Web Scraping Runner

Executes web scraping for epicbike.cl and bluefishing.cl
Saves results to JSON files and optionally to Supabase
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.extractors.epicbike_scraper import EpicBikeScraper
from src.extractors.bluefishing_scraper import BlueFishingScraper
from src.extractors.base_scraper import ScrapingResult
from src.utils.logger import setup_logger

logger = setup_logger(__name__)
console = Console()


def save_results_to_json(result: ScrapingResult, site_name: str, output_dir: str = "data/scraped"):
    """
    Save scraping results to JSON files

    Args:
        result: ScrapingResult object
        site_name: Name of the site (epicbike or bluefishing)
        output_dir: Output directory for JSON files
    """
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save products
    products_file = output_path / f"{site_name}_products_{timestamp}.json"
    with open(products_file, 'w', encoding='utf-8') as f:
        json.dump(result.products, f, indent=2, ensure_ascii=False)

    # Save categories
    categories_file = output_path / f"{site_name}_categories_{timestamp}.json"
    with open(categories_file, 'w', encoding='utf-8') as f:
        json.dump(result.categories, f, indent=2, ensure_ascii=False)

    # Save summary
    summary = {
        'batch_id': result.batch_id,
        'extraction_timestamp': result.extraction_timestamp,
        'success': result.success,
        'total_products': result.total_products,
        'total_categories': result.total_categories,
        'duration_seconds': result.duration_seconds,
        'error_message': result.error_message,
    }

    summary_file = output_path / f"{site_name}_summary_{timestamp}.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    console.print(f"[green]✓[/green] Results saved to {output_path}")
    console.print(f"  - Products: {products_file}")
    console.print(f"  - Categories: {categories_file}")
    console.print(f"  - Summary: {summary_file}")


def save_results_to_supabase(result: ScrapingResult, site_name: str):
    """
    Save scraping results to Supabase database

    Args:
        result: ScrapingResult object
        site_name: Name of the site (epicbike or bluefishing)
    """
    try:
        from dotenv import load_dotenv
        from src.database.supabase_client import get_supabase_client

        load_dotenv()

        client = get_supabase_client()

        # Save to web_products table
        if result.products:
            # Add site_name to each product
            for product in result.products:
                product['site'] = site_name

            # Insert products (using upsert to avoid duplicates)
            response = client.table('web_products').upsert(result.products).execute()
            console.print(f"[green]✓[/green] Saved {len(result.products)} products to Supabase")

        # Save to web_categories table
        if result.categories:
            # Add site_name to each category
            for category in result.categories:
                category['site'] = site_name

            # Insert categories
            response = client.table('web_categories').upsert(result.categories).execute()
            console.print(f"[green]✓[/green] Saved {len(result.categories)} categories to Supabase")

    except Exception as e:
        logger.error(f"Error saving to Supabase: {e}")
        console.print(f"[yellow]⚠[/yellow] Could not save to Supabase: {e}")


def display_results_table(results: dict):
    """
    Display results summary in a table

    Args:
        results: Dictionary with site names as keys and ScrapingResult as values
    """
    table = Table(title="Web Scraping Results")

    table.add_column("Site", style="cyan", no_wrap=True)
    table.add_column("Status", style="green")
    table.add_column("Products", justify="right", style="yellow")
    table.add_column("Categories", justify="right", style="blue")
    table.add_column("Duration", justify="right", style="magenta")

    for site_name, result in results.items():
        status = "✓ Success" if result.success else "✗ Failed"
        status_style = "green" if result.success else "red"

        table.add_row(
            site_name.title(),
            f"[{status_style}]{status}[/{status_style}]",
            str(result.total_products),
            str(result.total_categories),
            f"{result.duration_seconds:.1f}s"
        )

    console.print()
    console.print(table)
    console.print()


def main():
    parser = argparse.ArgumentParser(description="Web scraping for EpicBike.cl and BlueFishing.cl")

    parser.add_argument(
        "--sites",
        nargs='+',
        choices=['epicbike', 'bluefishing', 'all'],
        default=['all'],
        help="Sites to scrape (default: all)"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode (default: True)"
    )

    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser in visible mode"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/scraped",
        help="Output directory for JSON files (default: data/scraped)"
    )

    parser.add_argument(
        "--save-to-db",
        action="store_true",
        help="Save results to Supabase database"
    )

    args = parser.parse_args()

    # Determine headless mode
    headless = args.headless and not args.no_headless

    # Determine which sites to scrape
    sites_to_scrape = []
    if 'all' in args.sites:
        sites_to_scrape = ['epicbike', 'bluefishing']
    else:
        sites_to_scrape = args.sites

    console.print("[bold blue]Web Scraping Started[/bold blue]")
    console.print(f"Sites: {', '.join(sites_to_scrape)}")
    console.print(f"Headless: {headless}")
    console.print(f"Output: {args.output_dir}")
    console.print()

    results = {}

    # Scrape EpicBike
    if 'epicbike' in sites_to_scrape:
        console.print("[bold cyan]Scraping EpicBike.cl...[/bold cyan]")

        try:
            with EpicBikeScraper(headless=headless) as scraper:
                result = scraper.scrape()
                results['epicbike'] = result

                # Save results
                save_results_to_json(result, 'epicbike', args.output_dir)

                if args.save_to_db:
                    save_results_to_supabase(result, 'epicbike')

        except Exception as e:
            logger.error(f"Error scraping EpicBike: {e}")
            console.print(f"[red]✗ Error scraping EpicBike: {e}[/red]")

        console.print()

    # Scrape BlueFishing
    if 'bluefishing' in sites_to_scrape:
        console.print("[bold cyan]Scraping BlueFishing.cl...[/bold cyan]")

        try:
            with BlueFishingScraper(headless=headless) as scraper:
                result = scraper.scrape()
                results['bluefishing'] = result

                # Save results
                save_results_to_json(result, 'bluefishing', args.output_dir)

                if args.save_to_db:
                    save_results_to_supabase(result, 'bluefishing')

        except Exception as e:
            logger.error(f"Error scraping BlueFishing: {e}")
            console.print(f"[red]✗ Error scraping BlueFishing: {e}[/red]")

        console.print()

    # Display results summary
    if results:
        display_results_table(results)

        # Overall summary
        total_products = sum(r.total_products for r in results.values())
        total_categories = sum(r.total_categories for r in results.values())

        console.print(f"[bold green]Total Products:[/bold green] {total_products}")
        console.print(f"[bold blue]Total Categories:[/bold blue] {total_categories}")
    else:
        console.print("[red]No results to display[/red]")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Scraping interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        console.print(f"[red]Fatal error: {e}[/red]")
        sys.exit(1)
