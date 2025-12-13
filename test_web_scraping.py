#!/usr/bin/env python3
"""
Quick test script for web scrapers

Tests basic functionality without full scraping
"""
import sys
from rich.console import Console
from rich.table import Table

from src.extractors.epicbike_scraper import EpicBikeScraper
from src.extractors.bluefishing_scraper import BlueFishingScraper
from src.utils.logger import setup_logger

logger = setup_logger(__name__)
console = Console()


def test_epicbike():
    """Test EpicBike scraper - extract only first category"""
    console.print("\n[bold cyan]Testing EpicBike Scraper[/bold cyan]")

    try:
        with EpicBikeScraper(headless=True) as scraper:
            # Test category extraction
            categories = scraper._extract_categories()

            if not categories:
                console.print("[red]✗ No categories found[/red]")
                return False

            console.print(f"[green]✓ Found {len(categories)} categories[/green]")

            # Show first 5 categories
            table = Table(title="EpicBike Categories (Sample)")
            table.add_column("Name", style="cyan")
            table.add_column("URL", style="blue")

            for cat in categories[:5]:
                table.add_row(cat['name'], cat['url'])

            console.print(table)

            # Test product extraction from first category
            if categories:
                first_category = categories[0]
                console.print(f"\n[yellow]Testing product extraction from: {first_category['name']}[/yellow]")

                # Only scrape first page
                soup = scraper.get_page(first_category['url'])
                products = scraper._extract_products_from_page(soup, first_category['name'])

                if products:
                    console.print(f"[green]✓ Found {len(products)} products on first page[/green]")

                    # Show first product details
                    if products:
                        product = products[0]
                        console.print("\n[bold]Sample Product:[/bold]")
                        for key, value in product.items():
                            if value:
                                console.print(f"  {key}: {value}")

                    return True
                else:
                    console.print("[yellow]⚠ No products found on first page[/yellow]")
                    return False

    except Exception as e:
        console.print(f"[red]✗ Error testing EpicBike: {e}[/red]")
        logger.error(f"EpicBike test error: {e}", exc_info=True)
        return False


def test_bluefishing():
    """Test BlueFishing scraper - extract only first category"""
    console.print("\n[bold cyan]Testing BlueFishing Scraper[/bold cyan]")

    try:
        with BlueFishingScraper(headless=True) as scraper:
            # Test category extraction
            categories = scraper._extract_categories()

            if not categories:
                console.print("[red]✗ No categories found[/red]")
                return False

            console.print(f"[green]✓ Found {len(categories)} categories[/green]")

            # Show first 5 categories
            table = Table(title="BlueFishing Categories (Sample)")
            table.add_column("Name", style="cyan")
            table.add_column("URL", style="blue")

            for cat in categories[:5]:
                table.add_row(cat['name'], cat['url'])

            console.print(table)

            # Test product extraction from first category
            if categories:
                first_category = categories[0]
                console.print(f"\n[yellow]Testing product extraction from: {first_category['name']}[/yellow]")

                # Only scrape first page
                soup = scraper.get_page(first_category['url'])
                products = scraper._extract_products_from_page(soup, first_category['name'])

                if products:
                    console.print(f"[green]✓ Found {len(products)} products on first page[/green]")

                    # Show first product details
                    if products:
                        product = products[0]
                        console.print("\n[bold]Sample Product:[/bold]")
                        for key, value in product.items():
                            if value:
                                console.print(f"  {key}: {value}")

                    return True
                else:
                    console.print("[yellow]⚠ No products found on first page[/yellow]")
                    return False

    except Exception as e:
        console.print(f"[red]✗ Error testing BlueFishing: {e}[/red]")
        logger.error(f"BlueFishing test error: {e}", exc_info=True)
        return False


def main():
    console.print("[bold blue]Web Scraping Test Suite[/bold blue]")
    console.print("Testing basic functionality without full scraping\n")

    results = {}

    # Test EpicBike
    results['epicbike'] = test_epicbike()

    # Test BlueFishing
    results['bluefishing'] = test_bluefishing()

    # Summary
    console.print("\n[bold]Test Summary[/bold]")

    summary_table = Table()
    summary_table.add_column("Site", style="cyan")
    summary_table.add_column("Status", style="green")

    for site, success in results.items():
        status = "✓ PASS" if success else "✗ FAIL"
        style = "green" if success else "red"
        summary_table.add_row(site.title(), f"[{style}]{status}[/{style}]")

    console.print(summary_table)

    # Exit code
    all_passed = all(results.values())
    if all_passed:
        console.print("\n[bold green]All tests passed! ✓[/bold green]")
        console.print("You can now run: [cyan]python run_web_scraping.py[/cyan]")
        sys.exit(0)
    else:
        console.print("\n[bold red]Some tests failed ✗[/bold red]")
        console.print("Check the errors above and ensure:")
        console.print("  1. Chrome/Chromium is installed")
        console.print("  2. Internet connection is working")
        console.print("  3. Websites are accessible")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal test error: {e}", exc_info=True)
        console.print(f"[red]Fatal error: {e}[/red]")
        sys.exit(1)
