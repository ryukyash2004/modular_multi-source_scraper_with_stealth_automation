# Review Scraper

A robust, modular Python review scraper for G2, Capterra, and TrustRadius using Playwright with stealth mode to bypass anti-bot detections.

## Design Philosophy

This tool is designed to remain **free and resilient** against aggressive bot detection on G2, Capterra, and TrustRadius. By implementing Playwright with the Stealth plugin, we bypass header-based blocks without requiring expensive residential proxies. The modular architecture allows for easy addition of new review sources by simply extending the `BaseScraper` class.

## Features

- **Modular Design**: Base scraper class with platform-specific implementations - easily extensible for new sources
- **Cost-Effective Anti-Bot Protection**: Uses Playwright with playwright-stealth to avoid 403 blocks without expensive residential proxies
- **Automatic Company Search**: Automatically finds company profile URLs
- **Date Filtering**: Only scrapes reviews within specified date range
- **Pagination Support**: Handles next buttons and infinite scrolling
- **Structured Output**: Exports to JSON with all review metadata
- **Error Handling**: Graceful handling of "Company Not Found" and "No Reviews in Range" errors

## Installation

1. Create and activate a virtual environment (recommended):
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
venv\Scripts\activate.bat
# On Linux/Mac:
source venv/bin/activate
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
python -m playwright install chromium
```

## Usage

**Important**: Make sure your virtual environment is activated before running the scraper.

Run the scraper using the CLI tool:

```bash
python main.py --company "Company Name" --start-date YYYY-MM-DD --end-date YYYY-MM-DD --source SOURCE
```

### Arguments

- `--company` or `--company-name`: Name of the company to scrape reviews for (required)
- `--start-date`: Start date in YYYY-MM-DD format (required)
- `--end-date`: End date in YYYY-MM-DD format (required)
- `--source`: Source platform - G2, Capterra, or TrustRadius (required)
- `--url`: Optional direct URL to company profile/reviews page (skips search if provided)

### Examples

```bash
# Using search (automatic company finding):
# Scrape G2 reviews for Microsoft
python main.py --company "Microsoft" --start-date 2023-01-01 --end-date 2023-12-31 --source G2

# Scrape Capterra reviews for Salesforce
python main.py --company "Salesforce" --start-date 2024-01-01 --end-date 2024-06-30 --source Capterra

# Using direct URL (recommended for G2/Capterra to avoid search issues):
# IMPORTANT: G2 uses product-level URLs, not company-level URLs
# Bad: https://www.g2.com/products/microsoft/reviews (parent company, redirects)
# Good: https://www.g2.com/products/microsoft-365/reviews (actual product reviews)
python main.py --company "Microsoft 365" --start-date 2023-01-01 --end-date 2023-12-31 --source G2 --url "https://www.g2.com/products/microsoft-365/reviews"

# Scrape Capterra reviews using direct URL
python main.py --company "Salesforce" --start-date 2024-01-01 --end-date 2024-06-30 --source Capterra --url "https://www.capterra.com/software/salesforce/reviews"
```

## Output

The scraper exports results to a JSON file named `reviews_[company]_[source].json` with the following structure:

```json
{
  "company_name": "Company Name",
  "source": "G2",
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "total_reviews": 150,
  "reviews": [
    {
      "title": "Review Title",
      "review_text": "Review content...",
      "date": "2023-06-15",
      "rating": "4.5",
      "reviewer_name": "John Doe"
    }
  ]
}
```

## Architecture

The modular architecture is designed for easy extensibility:

- `scraper/base_scraper.py`: Base class with common scraping logic, browser setup with stealth mode, and pagination handling
- `scraper/g2_scraper.py`: G2-specific implementation extending BaseScraper
- `scraper/capterra_scraper.py`: Capterra-specific implementation extending BaseScraper
- `scraper/trustradius_scraper.py`: TrustRadius-specific implementation extending BaseScraper
- `main.py`: CLI tool for running scrapers

### Adding New Sources

To add a new review source, simply create a new class extending `BaseScraper` and implement the abstract methods:
- `search_company()`: Find the company profile URL
- `navigate_to_reviews()`: Navigate to the reviews section
- `extract_reviews_from_page()`: Extract review data from the current page
- `has_next_page()`: Check if pagination is available
- `go_to_next_page()`: Navigate to the next page

## Error Handling

The scraper handles the following errors gracefully:

- **Company Not Found**: Raises a clear error message if the company cannot be found on the platform
- **No Reviews in Range**: Raises an error if no reviews exist within the specified date range
- **Network Errors**: Handles timeouts and network issues during scraping

## Notes

- **Cost-Effective Solution**: Uses Playwright with stealth mode instead of expensive residential proxies
- **Direct URL Support**: For G2 and Capterra, using `--url` is recommended to bypass dynamic search pages
- **G2 Product URLs**: G2 aggregates reviews at the product level, not company level. Use product URLs (e.g., `/products/microsoft-365/reviews`) not company URLs (e.g., `/products/microsoft/reviews`)
- **Stable Selectors**: Uses Schema.org `itemprop` attributes and `data-testid` for reliable extraction
- **Rating Extraction**: Ratings are extracted from `[itemprop="ratingValue"]` with `content` attribute priority
- **Pagination**: Uses stable attributes like `[data-testid="pagination-next"]` and `[aria-label="Next page"]`
- **Human-like Navigation**: Includes scrolling and random 2-4 second delays to trigger lazy-loading
- **Headed Browser**: Uses `headless=False` to bypass Cloudflare Turnstile and bot detection
- The scraper automatically stops when it reaches reviews older than the start date
- The modular architecture makes it easy to add new review sources without modifying existing code

