"""
G2 review scraper implementation with Schema.org attribute-based selectors.
"""
from typing import List, Dict, Optional
from scraper.base_scraper import BaseScraper
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError
import time
import re
import random


class G2Scraper(BaseScraper):
    """Scraper for G2 reviews using Schema.org attributes for stability."""
    
    BASE_URL = "https://www.g2.com"
    
    def _human_like_scroll_and_wait(self):
        """Human-like scrolling to trigger lazy-loading with random delay."""
        try:
            # Scroll to middle of page to trigger lazy-loading
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            # Random delay between 2-4 seconds (human-like)
            time.sleep(random.uniform(2, 4))
        except Exception as e:
            print(f"Error during human-like scroll: {e}")
    
    def search_company(self) -> Optional[str]:
        """Search for company on G2."""
        search_url = f"{self.BASE_URL}/search?query={self.company_name.replace(' ', '+')}"
        # Stealth is already applied in setup_browser, navigate directly
        self.page.goto(search_url, wait_until="networkidle")
        self._human_like_scroll_and_wait()
        
        # Look for company link in search results
        try:
            # Try to find company link - G2 typically shows products/companies in search
            company_link = self.page.query_selector(f"a[href*='/products/']:has-text('{self.company_name}')")
            if not company_link:
                # Try alternative selector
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
        """Navigate to reviews section with human-like behavior."""
        # G2 reviews are typically on the same page or under /reviews
        if '/reviews' not in profile_url:
            reviews_url = profile_url.rstrip('/') + '/reviews'
        else:
            reviews_url = profile_url
        
        # Stealth is already applied, navigate directly
        try:
            self.page.goto(reviews_url, wait_until="networkidle", timeout=30000)
            # Wait for page to be fully loaded and stable
            self.page.wait_for_load_state("domcontentloaded")
            time.sleep(2)  # Additional wait for any redirects
            # Human-like scroll and wait for dynamic content
            self._human_like_scroll_and_wait()
        except Exception as e:
            print(f"Error navigating to reviews page: {e}")
            # Try to continue anyway
            time.sleep(3)
    
    def extract_reviews_from_page(self) -> List[Dict]:
        """
        Extract reviews using Schema.org attributes (itemprop) - attribute-heavy, class-light.
        Prioritizes stable SEO tags over dynamic CSS classes.
        """
        reviews = []
        
        # Wait for page to be stable before extraction
        try:
            self.page.wait_for_load_state("networkidle", timeout=15000)
            # Additional wait for JavaScript to render reviews
            time.sleep(3)
        except:
            time.sleep(3)  # Wait even if networkidle times out
        
        try:
            # Wait for review elements to appear (they might load dynamically)
            try:
                # Wait for any review-like element to appear
                self.page.wait_for_selector('[itemprop="review"], [data-testid*="review"], [class*="review"]', timeout=10000, state="attached")
            except:
                print("No review elements appeared after waiting")
            
            # PRIMARY: Use Schema.org itemprop="review" - these are stable SEO tags
            review_elements = self.page.query_selector_all('[itemprop="review"], div[itemprop="review"], article[itemprop="review"]')
            print(f"Found {len(review_elements)} review elements with itemprop='review'")
            
            if not review_elements:
                # SECONDARY: Try data-testid attributes
                review_elements = self.page.query_selector_all('[data-testid*="review"], [data-testid*="ReviewCard"]')
                print(f"Found {len(review_elements)} review elements with data-testid")
            
            if not review_elements:
                # TERTIARY: Fallback to class-based (should rarely be needed)
                review_elements = self.page.query_selector_all('div[class*="review"], article[class*="review"]')
                print(f"Found {len(review_elements)} review elements with class-based selectors")
            
            if not review_elements:
                # DEBUG: Check what's actually on the page
                current_url = self.page.url
                page_title = self.page.title()
                print(f"DEBUG: Current URL: {current_url}")
                print(f"DEBUG: Page title: {page_title}")
                
                # Try to find any elements at all
                body = self.page.query_selector('body')
                if body:
                    body_text = body.inner_text()[:200] if body else "No body"
                    print(f"DEBUG: Page body preview: {body_text}...")
                
                # Try more generic selectors
                review_elements = self.page.query_selector_all('[class*="Review"], [class*="review"]')
                print(f"Found {len(review_elements)} elements with Review/review in class")
            
            for element in review_elements:
                try:
                    review = {}
                    
                    # Extract title - Schema.org itemprop="name" first
                    title_elem = element.query_selector('[itemprop="name"], h3[itemprop="name"], h4[itemprop="name"]')
                    if not title_elem:
                        title_elem = element.query_selector('[data-testid*="title"]')
                    if not title_elem:
                        title_elem = element.query_selector('h3, h4')
                    review['title'] = title_elem.inner_text().strip() if title_elem else ""
                    
                    # Extract review text - Schema.org itemprop="reviewBody" first
                    text_elem = element.query_selector('[itemprop="reviewBody"]')
                    if not text_elem:
                        text_elem = element.query_selector('[itemprop="description"]')
                    if not text_elem:
                        text_elem = element.query_selector('[data-testid*="review-text"], [data-testid*="review-body"]')
                    if not text_elem:
                        text_elem = element.query_selector('p')
                    review['review_text'] = text_elem.inner_text().strip() if text_elem else ""
                    
                    # Extract rating - Schema.org itemprop="ratingValue" first
                    rating_elem = element.query_selector('[itemprop="ratingValue"]')
                    if rating_elem:
                        # Prioritize content attribute from meta tags
                        rating_text = rating_elem.get_attribute('content') or rating_elem.get_attribute('aria-label') or rating_elem.inner_text()
                        rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                        review['rating'] = rating_match.group(1) if rating_match else ""
                    else:
                        # Try data-testid
                        rating_elem = element.query_selector('[data-testid*="rating"], [data-testid*="star-rating"]')
                        if rating_elem:
                            rating_text = rating_elem.get_attribute('content') or rating_elem.get_attribute('aria-label') or rating_elem.inner_text()
                            rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                            review['rating'] = rating_match.group(1) if rating_match else ""
                        else:
                            # Fallback: find rating in text
                            rating_text = element.inner_text()
                            rating_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:out of|/)\s*5', rating_text, re.IGNORECASE)
                            review['rating'] = rating_match.group(1) if rating_match else ""
                    
                    # Extract date - Schema.org itemprop="datePublished" with content attribute priority
                    # Look for meta[itemprop="datePublished"] first (returns clean YYYY-MM-DD)
                    date_elem = element.query_selector('meta[itemprop="datePublished"]')
                    if date_elem:
                        date_str = date_elem.get_attribute('content')
                        review['date'] = date_str.strip() if date_str else ""
                    else:
                        # Try time[itemprop="datePublished"] with datetime attribute
                        date_elem = element.query_selector('time[itemprop="datePublished"]')
                        if date_elem:
                            date_str = date_elem.get_attribute('datetime') or date_elem.get_attribute('content')
                            review['date'] = date_str.strip() if date_str else ""
                        else:
                            # Try [itemprop="datePublished"] with content or datetime
                            date_elem = element.query_selector('[itemprop="datePublished"]')
                            if date_elem:
                                date_str = date_elem.get_attribute('content') or date_elem.get_attribute('datetime') or date_elem.inner_text()
                                review['date'] = date_str.strip() if date_str else ""
                            else:
                                # Fallback to data-testid or time tag
                                date_elem = element.query_selector('[data-testid*="date"], time[datetime]')
                                if date_elem:
                                    date_str = date_elem.get_attribute('datetime') or date_elem.get_attribute('content') or date_elem.inner_text()
                                    review['date'] = date_str.strip() if date_str else ""
                    
                    # Extract reviewer name - Schema.org itemprop="author" first
                    reviewer_elem = element.query_selector('[itemprop="author"] [itemprop="name"], [itemprop="author"]')
                    if not reviewer_elem:
                        reviewer_elem = element.query_selector('[data-testid*="reviewer"], [data-testid*="author"]')
                    if not reviewer_elem:
                        reviewer_elem = element.query_selector('[itemprop="name"]')
                    review['reviewer_name'] = reviewer_elem.inner_text().strip() if reviewer_elem else ""
                    
                    if review.get('review_text') or review.get('title'):
                        reviews.append(review)
                        print(f"Extracted review: {review.get('title', 'No title')[:50]}... | Date: {review.get('date', 'No date')} | Rating: {review.get('rating', 'No rating')}")
                        
                except Exception as e:
                    print(f"Error extracting review: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error finding review elements: {e}")
        
        return reviews
    
    def has_next_page(self) -> bool:
        """Check if there's a next page using stable attribute selectors."""
        try:
            # PRIMARY: Use stable data-testid and aria-label attributes
            next_button = self.page.query_selector('[data-testid="pagination-next"], [data-testid*="next"], [aria-label="Next page"], [aria-label*="Next page"]')
            if next_button:
                disabled = next_button.get_attribute('disabled')
                aria_disabled = next_button.get_attribute('aria-disabled')
                # Button is enabled if not disabled and aria-disabled is not "true"
                return disabled is None and aria_disabled != "true"
            
            # SECONDARY: Try aria-label with "Next" text
            next_button = self.page.query_selector('a[aria-label*="Next"], button[aria-label*="Next"]')
            if next_button:
                disabled = next_button.get_attribute('disabled')
                aria_disabled = next_button.get_attribute('aria-disabled')
                return disabled is None and aria_disabled != "true"
            
            # TERTIARY: Check pagination container for next link
            pagination = self.page.query_selector('[class*="pagination"], [data-testid*="pagination"]')
            if pagination:
                next_link = pagination.query_selector('[data-testid="pagination-next"], [aria-label="Next page"], a[aria-label*="Next"]')
                if next_link:
                    disabled = next_link.get_attribute('disabled')
                    aria_disabled = next_link.get_attribute('aria-disabled')
                    return disabled is None and aria_disabled != "true"
            
            return False
        except Exception as e:
            print(f"Error checking for next page: {e}")
            return False
    
    def go_to_next_page(self):
        """Navigate to next page with human-like behavior using stable selectors."""
        try:
            # PRIMARY: Use stable data-testid and aria-label attributes
            next_button = self.page.query_selector('[data-testid="pagination-next"], [data-testid*="next"], [aria-label="Next page"], [aria-label*="Next page"]')
            if not next_button:
                # SECONDARY: Try aria-label with "Next" text
                next_button = self.page.query_selector('a[aria-label*="Next"], button[aria-label*="Next"]')
            
            if next_button:
                # Check if button is enabled
                disabled = next_button.get_attribute('disabled')
                aria_disabled = next_button.get_attribute('aria-disabled')
                if disabled is None and aria_disabled != "true":
                    next_button.click()
                    self.page.wait_for_load_state("networkidle", timeout=10000)
                    # Human-like scroll and wait for dynamic content
                    self._human_like_scroll_and_wait()
                else:
                    print("Next button is disabled")
        except PlaywrightTimeoutError:
            print("Timeout waiting for next page to load")
        except Exception as e:
            print(f"Error navigating to next page: {e}")
