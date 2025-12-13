"""
BlueFishing.cl Web Scraper

Extracts products and categories from bluefishing.cl
"""
import time
from typing import Dict, List, Any, Optional, Set
from datetime import datetime
from urllib.parse import urljoin, urlparse, parse_qs

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from src.extractors.base_scraper import BaseScraper, ScrapingResult
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class BlueFishingScraper(BaseScraper):
    """
    Scraper for bluefishing.cl

    Extracts:
    - Product categories (Señuelos, Carretes, Cañas, etc.)
    - Product details (name, price, SKU, description, images, brand)
    """

    def __init__(self, headless: bool = True):
        super().__init__(base_url="https://bluefishing.cl", headless=headless, use_selenium=True)
        self.products: List[Dict[str, Any]] = []
        self.categories: List[Dict[str, Any]] = []
        self.visited_urls: Set[str] = set()

    def _extract_categories(self) -> List[Dict[str, Any]]:
        """
        Extract all product categories from the main navigation

        Returns:
            List of category dictionaries
        """
        logger.info("Extracting categories from bluefishing.cl")

        try:
            soup = self.get_page(self.base_url)

            categories = []

            # Try common WooCommerce category selectors
            category_selectors = [
                ('nav.woocommerce-navigation ul.menu li.menu-item a', 'menu'),
                ('ul.product-categories li a', 'product-categories'),
                ('nav ul.menu li a', 'nav-menu'),
                ('.product-categories a', 'categories'),
                ('aside.widget_product_categories ul li a', 'widget'),
                ('.main-navigation ul.menu li a', 'main-nav'),
            ]

            for selector, source in category_selectors:
                category_links = soup.select(selector)

                if category_links:
                    logger.info(f"Found {len(category_links)} category links using selector: {selector}")

                    for link in category_links:
                        name = self.extract_text(link)
                        url = self.extract_attribute(link, 'href')

                        if not name or not url:
                            continue

                        # Filter out non-category links
                        if any(x in url.lower() for x in ['/producto/', '/cart', '/checkout', '/my-account', '#', '/contacto', '/nosotros']):
                            continue

                        # Make URL absolute
                        url = urljoin(self.base_url, url)

                        # Check if it's likely a category
                        if any(x in url.lower() for x in ['/categoria/', '/category/', '/product-category/']):
                            category = {
                                'name': name,
                                'url': url,
                                'source': source,
                                'extracted_at': self.extraction_timestamp
                            }

                            # Avoid duplicates
                            if url not in self.visited_urls:
                                categories.append(category)
                                self.visited_urls.add(url)

                    if categories:
                        break

            # If no categories found via navigation, try to find sitemap
            if not categories:
                logger.info("No categories found via navigation, trying sitemap")
                categories = self._extract_categories_from_sitemap()

            logger.info(f"Extracted {len(categories)} categories")
            return categories

        except Exception as e:
            logger.error(f"Error extracting categories: {e}")
            return []

    def _extract_categories_from_sitemap(self) -> List[Dict[str, Any]]:
        """
        Try to extract categories from sitemap

        Returns:
            List of category dictionaries
        """
        categories = []

        sitemap_urls = [
            f"{self.base_url}/sitemap.xml",
            f"{self.base_url}/product-sitemap.xml",
            f"{self.base_url}/sitemap_index.xml",
        ]

        for sitemap_url in sitemap_urls:
            try:
                soup = self.get_page(sitemap_url)

                # Look for category URLs in sitemap
                urls = soup.find_all('url')

                for url_tag in urls:
                    loc = url_tag.find('loc')
                    if loc:
                        url = loc.get_text(strip=True)

                        if any(x in url.lower() for x in ['/categoria/', '/category/', '/product-category/']):
                            # Extract category name from URL
                            parts = url.rstrip('/').split('/')
                            name = parts[-1].replace('-', ' ').title()

                            category = {
                                'name': name,
                                'url': url,
                                'source': 'sitemap',
                                'extracted_at': self.extraction_timestamp
                            }

                            if url not in self.visited_urls:
                                categories.append(category)
                                self.visited_urls.add(url)

                if categories:
                    break

            except Exception as e:
                logger.debug(f"Could not fetch sitemap {sitemap_url}: {e}")
                continue

        return categories

    def _extract_products_from_category(self, category_url: str, category_name: str) -> List[Dict[str, Any]]:
        """
        Extract all products from a category page (with pagination)

        Args:
            category_url: URL of the category page
            category_name: Name of the category

        Returns:
            List of product dictionaries
        """
        logger.info(f"Extracting products from category: {category_name}")

        products = []
        page = 1
        has_more_pages = True

        while has_more_pages:
            try:
                # Add page number to URL
                if page == 1:
                    url = category_url
                else:
                    # Common pagination patterns
                    if '?' in category_url:
                        url = f"{category_url}&page={page}"
                    else:
                        url = f"{category_url}/page/{page}/"

                logger.info(f"Scraping page {page}: {url}")
                soup = self.get_page(url)

                # Extract products from current page
                page_products = self._extract_products_from_page(soup, category_name)

                if not page_products:
                    has_more_pages = False
                else:
                    products.extend(page_products)

                    # Check if there's a next page
                    next_page = soup.find('a', class_=['next', 'next-page', 'page-numbers'])
                    if not next_page:
                        has_more_pages = False
                    else:
                        page += 1

                    # Safety limit
                    if page > 50:
                        logger.warning(f"Reached page limit (50) for category: {category_name}")
                        has_more_pages = False

            except Exception as e:
                logger.error(f"Error extracting products from page {page} of {category_name}: {e}")
                has_more_pages = False

        logger.info(f"Extracted {len(products)} products from category: {category_name}")
        return products

    def _extract_products_from_page(self, soup: BeautifulSoup, category_name: str) -> List[Dict[str, Any]]:
        """
        Extract products from a single page

        Args:
            soup: BeautifulSoup object of the page
            category_name: Name of the category

        Returns:
            List of product dictionaries
        """
        products = []

        # Try common WooCommerce product selectors
        product_selectors = [
            'ul.products li.product',
            '.products .product',
            'article.product',
            '.product-item',
            '.product-grid .product',
        ]

        product_elements = []
        for selector in product_selectors:
            product_elements = soup.select(selector)
            if product_elements:
                logger.debug(f"Found {len(product_elements)} products using selector: {selector}")
                break

        for element in product_elements:
            try:
                # Extract product data
                product = self._extract_product_data(element, category_name)

                if product and product.get('url'):
                    # Get detailed product info from product page
                    detailed_product = self._extract_product_details(product['url'])

                    if detailed_product:
                        product.update(detailed_product)

                    products.append(product)

            except Exception as e:
                logger.error(f"Error extracting product: {e}")
                continue

        return products

    def _extract_product_data(self, element, category_name: str) -> Optional[Dict[str, Any]]:
        """
        Extract basic product data from product listing element

        Args:
            element: BeautifulSoup element
            category_name: Category name

        Returns:
            Product dictionary or None
        """
        # Product name
        name_elem = element.select_one('.woocommerce-loop-product__title, h2.product-title, h3.product-title, .product-name, .product-title a')
        name = self.extract_text(name_elem)

        # Product URL
        link_elem = element.select_one('a.woocommerce-LoopProduct-link, a.product-link, a')
        url = self.extract_attribute(link_elem, 'href')

        # Price
        price_elem = element.select_one('.price .amount, .price, span.woocommerce-Price-amount')
        price_str = self.extract_text(price_elem)
        price = self.clean_price(price_str)

        # Image
        img_elem = element.select_one('img')
        image_url = self.extract_attribute(img_elem, 'src') or self.extract_attribute(img_elem, 'data-src')

        # Brand (if available in listing)
        brand_elem = element.select_one('.product-brand, .brand')
        brand = self.extract_text(brand_elem) if brand_elem else None

        if not name or not url:
            return None

        # Make URL absolute
        url = urljoin(self.base_url, url)

        return {
            'name': name,
            'url': url,
            'price': price,
            'image_url': image_url,
            'category': category_name,
            'brand': brand,
            'extracted_at': self.extraction_timestamp,
            'batch_id': self.batch_id,
        }

    def _extract_product_details(self, product_url: str) -> Optional[Dict[str, Any]]:
        """
        Extract detailed product information from product page

        Args:
            product_url: URL of the product page

        Returns:
            Product details dictionary or None
        """
        try:
            logger.debug(f"Fetching product details: {product_url}")
            soup = self.get_page(product_url)

            details = {}

            # SKU
            sku_elem = soup.select_one('.sku, .product_meta .sku')
            if sku_elem:
                details['sku'] = self.extract_text(sku_elem)

            # Description
            desc_elem = soup.select_one('.woocommerce-product-details__short-description, .product-description, .product-short-description')
            if desc_elem:
                details['description'] = self.extract_text(desc_elem)

            # Stock status
            stock_elem = soup.select_one('.stock, .availability')
            if stock_elem:
                details['stock_status'] = self.extract_text(stock_elem)

            # Brand (if not already extracted)
            if not details.get('brand'):
                brand_elem = soup.select_one('.product_meta .brand, .product-brand, .posted_in a')
                if brand_elem:
                    details['brand'] = self.extract_text(brand_elem)

            # Additional categories/tags
            categories = []
            category_elems = soup.select('.posted_in a, .product_meta .posted_in a')
            for cat in category_elems:
                categories.append(self.extract_text(cat))
            if categories:
                details['categories'] = categories

            # Tags
            tags = []
            tag_elems = soup.select('.tagged_as a, .product_meta .tagged_as a')
            for tag in tag_elems:
                tags.append(self.extract_text(tag))
            if tags:
                details['tags'] = tags

            return details

        except Exception as e:
            logger.error(f"Error extracting product details from {product_url}: {e}")
            return None

    def scrape(self) -> ScrapingResult:
        """
        Main scraping method

        Returns:
            ScrapingResult with products and categories
        """
        start_time = time.time()

        try:
            logger.info("Starting BlueFishing.cl scraping")

            # Extract categories
            self.categories = self._extract_categories()

            # Extract products from each category
            for category in self.categories:
                category_products = self._extract_products_from_category(
                    category['url'],
                    category['name']
                )
                self.products.extend(category_products)

            duration = time.time() - start_time

            logger.info(f"Scraping completed: {len(self.products)} products, {len(self.categories)} categories")

            return ScrapingResult(
                success=True,
                products=self.products,
                categories=self.categories,
                total_products=len(self.products),
                total_categories=len(self.categories),
                batch_id=self.batch_id,
                extraction_timestamp=self.extraction_timestamp,
                duration_seconds=duration,
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Error during scraping: {e}")

            return ScrapingResult(
                success=False,
                products=self.products,
                categories=self.categories,
                total_products=len(self.products),
                total_categories=len(self.categories),
                batch_id=self.batch_id,
                extraction_timestamp=self.extraction_timestamp,
                duration_seconds=duration,
                error_message=str(e),
            )
