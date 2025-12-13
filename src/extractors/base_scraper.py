"""
Base Web Scraper

Provides common functionality for web scraping with Selenium and BeautifulSoup.
"""
import time
import random
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from src.utils.logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class ScrapingResult:
    """Results from a scraping operation"""
    success: bool
    products: List[Dict[str, Any]]
    categories: List[Dict[str, Any]]
    total_products: int
    total_categories: int
    batch_id: str
    extraction_timestamp: str
    duration_seconds: float
    error_message: Optional[str] = None


class BaseScraper:
    """
    Base scraper with common web scraping functionality
    """

    def __init__(self, base_url: str, headless: bool = True, use_selenium: bool = True):
        """
        Initialize base scraper

        Args:
            base_url: Base URL of the website to scrape
            headless: Run browser in headless mode
            use_selenium: Use Selenium for JavaScript rendering
        """
        self.base_url = base_url.rstrip('/')
        self.headless = headless
        self.use_selenium = use_selenium
        self.driver: Optional[webdriver.Chrome] = None
        self.batch_id = str(uuid4())
        self.extraction_timestamp = datetime.utcnow().isoformat()

        # Request session for non-JS pages
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-CL,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })

    def _init_driver(self) -> webdriver.Chrome:
        """Initialize Selenium WebDriver"""
        if self.driver:
            return self.driver

        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)

        # Remove webdriver property
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        logger.info("Selenium WebDriver initialized")
        return self.driver

    def _close_driver(self):
        """Close Selenium WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("Selenium WebDriver closed")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _get_page_selenium(self, url: str, wait_time: int = 10) -> BeautifulSoup:
        """
        Get page content using Selenium

        Args:
            url: URL to fetch
            wait_time: Time to wait for page load

        Returns:
            BeautifulSoup object
        """
        driver = self._init_driver()

        try:
            logger.info(f"Fetching URL with Selenium: {url}")
            driver.get(url)

            # Wait for body to be present
            WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # Random delay to mimic human behavior
            time.sleep(random.uniform(1, 3))

            # Scroll to load lazy-loaded content
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)

            page_source = driver.page_source
            return BeautifulSoup(page_source, 'lxml')

        except TimeoutException:
            logger.error(f"Timeout loading page: {url}")
            raise
        except Exception as e:
            logger.error(f"Error fetching page with Selenium: {url} - {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _get_page_requests(self, url: str) -> BeautifulSoup:
        """
        Get page content using requests

        Args:
            url: URL to fetch

        Returns:
            BeautifulSoup object
        """
        try:
            logger.info(f"Fetching URL with requests: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            # Random delay
            time.sleep(random.uniform(0.5, 1.5))

            return BeautifulSoup(response.content, 'lxml')

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching page with requests: {url} - {e}")
            raise

    def get_page(self, url: str) -> BeautifulSoup:
        """
        Get page content (automatically chooses Selenium or requests)

        Args:
            url: URL to fetch

        Returns:
            BeautifulSoup object
        """
        if self.use_selenium:
            return self._get_page_selenium(url)
        else:
            return self._get_page_requests(url)

    def extract_text(self, element, default: str = "") -> str:
        """
        Safely extract text from BeautifulSoup element

        Args:
            element: BeautifulSoup element
            default: Default value if element is None

        Returns:
            Extracted text or default
        """
        if element is None:
            return default
        return element.get_text(strip=True)

    def extract_attribute(self, element, attribute: str, default: str = "") -> str:
        """
        Safely extract attribute from BeautifulSoup element

        Args:
            element: BeautifulSoup element
            attribute: Attribute name
            default: Default value if element is None

        Returns:
            Attribute value or default
        """
        if element is None:
            return default
        return element.get(attribute, default)

    def clean_price(self, price_str: str) -> Optional[float]:
        """
        Clean and convert price string to float

        Args:
            price_str: Price string (e.g., "$12.990", "12990")

        Returns:
            Price as float or None
        """
        if not price_str:
            return None

        # Remove currency symbols, dots, commas
        clean = price_str.replace('$', '').replace('.', '').replace(',', '').strip()

        try:
            return float(clean)
        except ValueError:
            logger.warning(f"Could not parse price: {price_str}")
            return None

    def scrape(self) -> ScrapingResult:
        """
        Main scraping method - to be implemented by subclasses

        Returns:
            ScrapingResult
        """
        raise NotImplementedError("Subclasses must implement scrape() method")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources"""
        self._close_driver()
