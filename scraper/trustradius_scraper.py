"""
TrustRadius review scraper implementation.
"""
from typing import List, Dict, Optional
from scraper.base_scraper import BaseScraper
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
import time
import re


class TrustRadiusScraper(BaseScraper):
    """Scraper for TrustRadius reviews."""
    
    BASE_URL = "https://www.trustradius.com"
    
    def search_company(self) -> Optional[str]:
        """Search for company on TrustRadius."""
        search_url = f"{self.BASE_URL}/search?q={self.company_name.replace(' ', '+')}"
        self.page.goto(search_url, wait_until="networkidle")
        time.sleep(2)
        
        try:
            # TrustRadius search results
            company_link = self.page.query_selector(f"a[href*='/products/']:has-text('{self.company_name}')")
            if not company_link:
                company_link = self.page.query_selector(f"a:has-text('{self.company_name}')")
            
            if company_link:
                href = company_link.get_attribute('href')
                if href:
                    if href.startswith('/'):
                        return f"{self.BASE_URL}{href}"
                    return href
        except Exception as e:
            print(f"Error searching for company: {e}")
        
        return None
    
    def navigate_to_reviews(self, profile_url: str):
        """Navigate to reviews section."""
        # TrustRadius reviews are typically under /reviews
        if '/reviews' not in profile_url:
            reviews_url = profile_url.rstrip('/') + '/reviews'
        else:
            reviews_url = profile_url
        
        self.page.goto(reviews_url, wait_until="networkidle")
        time.sleep(3)
    
    def extract_reviews_from_page(self) -> List[Dict]:
        """Extract reviews from current TrustRadius page."""
        reviews = []
        
        try:
            # TrustRadius review selectors
            review_elements = self.page.query_selector_all('div[class*="review"], article[class*="review"], div[data-testid*="review"]')
            
            if not review_elements:
                review_elements = self.page.query_selector_all('div.review-item, .review-card, [class*="ReviewCard"], [class*="review-card"]')
            
            for element in review_elements:
                try:
                    review = {}
                    
                    # Extract title
                    title_elem = element.query_selector('h3, h4, [class*="title"], [class*="Title"], [class*="review-title"]')
                    review['title'] = title_elem.inner_text().strip() if title_elem else ""
                    
                    # Extract review text
                    text_elem = element.query_selector('p, div[class*="text"], div[class*="content"], [class*="review-text"], [class*="review-body"]')
                    review['review_text'] = text_elem.inner_text().strip() if text_elem else ""
                    
                    # Extract rating
                    rating_elem = element.query_selector('[class*="rating"], [class*="star"], svg[class*="star"], [class*="review-rating"]')
                    if rating_elem:
                        rating_text = rating_elem.get_attribute('aria-label') or rating_elem.get_attribute('title') or rating_elem.inner_text()
                        rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                        review['rating'] = rating_match.group(1) if rating_match else ""
                    else:
                        rating_text = element.inner_text()
                        rating_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:out of|/|stars?)\s*5', rating_text, re.IGNORECASE)
                        review['rating'] = rating_match.group(1) if rating_match else ""
                    
                    # Extract date
                    date_elem = element.query_selector('[class*="date"], time, [datetime], [class*="review-date"]')
                    if date_elem:
                        date_str = date_elem.get_attribute('datetime') or date_elem.inner_text()
                        review['date'] = date_str.strip()
                    else:
                        date_text = element.inner_text()
                        date_match = re.search(r'(\w+\s+\d{1,2},?\s+\d{4})', date_text)
                        review['date'] = date_match.group(1) if date_match else ""
                    
                    # Extract reviewer name
                    reviewer_elem = element.query_selector('[class*="author"], [class*="reviewer"], [class*="user"], [class*="reviewer-name"]')
                    review['reviewer_name'] = reviewer_elem.inner_text().strip() if reviewer_elem else ""
                    
                    if review.get('review_text') or review.get('title'):
                        reviews.append(review)
                        
                except Exception as e:
                    print(f"Error extracting review: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error finding review elements: {e}")
        
        return reviews
    
    def has_next_page(self) -> bool:
        """Check if there's a next page."""
        try:
            next_button = self.page.query_selector('a[aria-label*="Next"], button[aria-label*="Next"], a:has-text("Next"), button:has-text("Next")')
            if next_button:
                return not next_button.get_attribute('disabled')
            
            pagination = self.page.query_selector('[class*="pagination"]')
            if pagination:
                next_link = pagination.query_selector('a[aria-label*="Next"], a:has-text("Next")')
                return next_link is not None and not next_link.get_attribute('disabled')
            
            return False
        except:
            return False
    
    def go_to_next_page(self):
        """Navigate to next page."""
        try:
            next_button = self.page.query_selector('a[aria-label*="Next"], button[aria-label*="Next"], a:has-text("Next"), button:has-text("Next")')
            if next_button:
                next_button.click()
                self.page.wait_for_load_state("networkidle", timeout=10000)
                time.sleep(2)
        except PlaywrightTimeoutError:
            print("Timeout waiting for next page to load")
        except Exception as e:
            print(f"Error navigating to next page: {e}")

