"""
Base scraper class for review scraping from various platforms.

This base class provides a modular architecture that allows easy extension for new
review sources. It uses Playwright with stealth mode to bypass aggressive bot detection
without requiring expensive residential proxies, keeping the tool free and resilient.

To add a new review source, extend this class and implement the abstract methods:
- search_company(): Find the company profile URL
- navigate_to_reviews(): Navigate to the reviews section
- extract_reviews_from_page(): Extract review data from the current page
- has_next_page(): Check if pagination is available
- go_to_next_page(): Navigate to the next page
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Optional
from playwright.sync_api import Page, Browser, BrowserContext
from playwright_stealth import Stealth
import json
import os
import time


class BaseScraper(ABC):
    """Base class for all review scrapers."""
    
    def __init__(self, company_name: str, start_date: str, end_date: str, profile_url: Optional[str] = None):
        """
        Initialize the base scraper.
        
        Args:
            company_name: Name of the company to scrape reviews for
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            profile_url: Optional direct URL to company profile (skips search if provided)
        """
        self.company_name = company_name
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.end_date = datetime.strptime(end_date, "%Y-%m-%d")
        self.profile_url = profile_url
        self.reviews: List[Dict] = []
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
    def setup_browser(self):
        """
        Setup browser with stealth mode.
        
        Uses playwright-stealth to bypass header-based bot detection without
        requiring expensive residential proxies. This keeps the tool free and
        resilient against aggressive anti-bot measures on G2, Capterra, and TrustRadius.
        """
        from playwright.sync_api import sync_playwright
        
        self.playwright = sync_playwright().start()
        # Use headless=False to bypass Cloudflare Turnstile and bot detection
        self.browser = self.playwright.chromium.launch(headless=False)
        self.context = self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        self.page = self.context.new_page()
        # Apply stealth mode BEFORE any navigation to bypass bot detection
        stealth = Stealth()
        stealth.apply_stealth_sync(self.page)
        
    def close_browser(self):
        """Close browser and cleanup."""
        if self.page:
            self.page.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if hasattr(self, 'playwright'):
            self.playwright.stop()
    
    @abstractmethod
    def search_company(self) -> Optional[str]:
        """
        Search for the company profile URL.
        
        Returns:
            Company profile URL or None if not found
        """
        pass
    
    @abstractmethod
    def extract_reviews_from_page(self) -> List[Dict]:
        """
        Extract reviews from the current page.
        
        Returns:
            List of review dictionaries
        """
        pass
    
    @abstractmethod
    def navigate_to_reviews(self, profile_url: str):
        """
        Navigate to the reviews section of the company profile.
        
        Args:
            profile_url: URL of the company profile
        """
        pass
    
    @abstractmethod
    def has_next_page(self) -> bool:
        """
        Check if there's a next page of reviews.
        
        Returns:
            True if next page exists, False otherwise
        """
        pass
    
    @abstractmethod
    def go_to_next_page(self):
        """Navigate to the next page of reviews."""
        pass
    
    def parse_date(self, date_str: str) -> Optional[datetime]:
        """
        Parse date string to datetime object.
        Override in subclasses for site-specific date formats.
        
        Args:
            date_str: Date string to parse
            
        Returns:
            Datetime object or None if parsing fails
        """
        # Common date formats
        formats = [
            "%Y-%m-%d",
            "%B %d, %Y",
            "%b %d, %Y",
            "%d %B %Y",
            "%d %b %Y",
            "%m/%d/%Y",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S"
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        
        # Try using dateutil for flexible parsing
        try:
            from dateutil import parser
            return parser.parse(date_str.strip())
        except:
            return None
    
    def is_date_in_range(self, review_date: datetime) -> bool:
        """
        Check if review date is within the specified range.
        
        Args:
            review_date: Date of the review
            
        Returns:
            True if date is in range, False otherwise
        """
        return self.start_date <= review_date <= self.end_date
    
    def scrape(self) -> List[Dict]:
        """
        Main scraping method.
        
        Returns:
            List of review dictionaries
        """
        try:
            self.setup_browser()
            
            # Use provided URL or search for company
            if self.profile_url:
                profile_url = self.profile_url
                print(f"Using provided URL: {profile_url}")
            else:
                profile_url = self.search_company()
                if not profile_url:
                    raise ValueError(f"Company '{self.company_name}' not found on {self.__class__.__name__}")
            
            # Navigate to reviews
            self.navigate_to_reviews(profile_url)
            
            # Scrape reviews with pagination
            while True:
                # Wait for page to load
                self.page.wait_for_load_state("networkidle", timeout=10000)
                # Human-like scrolling is handled in navigate_to_reviews and go_to_next_page
                
                # Extract reviews from current page
                page_reviews = self.extract_reviews_from_page()
                
                if not page_reviews:
                    break
                
                # Filter reviews by date and add to collection
                for review in page_reviews:
                    if review.get('date'):
                        review_date = self.parse_date(review['date'])
                        if review_date and self.is_date_in_range(review_date):
                            self.reviews.append(review)
                        elif review_date and review_date < self.start_date:
                            # If we've gone past the start date, stop scraping
                            return self.reviews
                
                # Check for next page
                if not self.has_next_page():
                    break
                
                # Go to next page
                self.go_to_next_page()
            
            if not self.reviews:
                raise ValueError(f"No reviews found for '{self.company_name}' in the date range {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}")
            
            return self.reviews
            
        except Exception as e:
            raise e
        finally:
            self.close_browser()
    
    def export_to_json(self, source: str):
        """
        Export reviews to JSON file.
        
        Args:
            source: Source platform name (G2, Capterra, or TrustRadius)
        """
        filename = f"reviews_{self.company_name.lower().replace(' ', '_')}_{source.lower()}.json"
        
        output_data = {
            "company_name": self.company_name,
            "source": source,
            "start_date": self.start_date.strftime("%Y-%m-%d"),
            "end_date": self.end_date.strftime("%Y-%m-%d"),
            "total_reviews": len(self.reviews),
            "reviews": self.reviews
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        return filename

