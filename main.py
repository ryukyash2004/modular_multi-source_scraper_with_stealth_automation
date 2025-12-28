"""
Main CLI tool for running review scrapers.
"""
import argparse
import sys
from scraper import G2Scraper, CapterraScraper, TrustRadiusScraper


def validate_date(date_string: str) -> bool:
    """Validate date format YYYY-MM-DD."""
    try:
        from datetime import datetime
        datetime.strptime(date_string, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Scrape reviews from G2, Capterra, or TrustRadius',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Using search (automatic company finding):
  python main.py --company "Microsoft" --start-date 2023-01-01 --end-date 2023-12-31 --source G2
  python main.py --company "Salesforce" --start-date 2024-01-01 --end-date 2024-06-30 --source Capterra
  
  # Using direct URL (skips search):
  python main.py --company "Microsoft" --start-date 2023-01-01 --end-date 2023-12-31 --source G2 --url "https://www.g2.com/products/microsoft/reviews"
  python main.py --company "Salesforce" --start-date 2024-01-01 --end-date 2024-06-30 --source Capterra --url "https://www.capterra.com/software/salesforce/reviews"
        """
    )
    
    parser.add_argument(
        '--company',
        '--company-name',
        dest='company_name',
        type=str,
        required=True,
        help='Name of the company to scrape reviews for'
    )
    
    parser.add_argument(
        '--start-date',
        type=str,
        required=True,
        help='Start date in YYYY-MM-DD format'
    )
    
    parser.add_argument(
        '--end-date',
        type=str,
        required=True,
        help='End date in YYYY-MM-DD format'
    )
    
    parser.add_argument(
        '--source',
        type=str,
        required=True,
        choices=['G2', 'Capterra', 'TrustRadius'],
        help='Source platform: G2, Capterra, or TrustRadius'
    )
    
    parser.add_argument(
        '--url',
        type=str,
        default=None,
        help='Optional: Direct URL to company profile/reviews page (skips search if provided)'
    )
    
    args = parser.parse_args()
    
    # Validate dates
    if not validate_date(args.start_date):
        print(f"Error: Invalid start date format. Expected YYYY-MM-DD, got: {args.start_date}")
        sys.exit(1)
    
    if not validate_date(args.end_date):
        print(f"Error: Invalid end date format. Expected YYYY-MM-DD, got: {args.end_date}")
        sys.exit(1)
    
    # Validate date range
    from datetime import datetime
    start = datetime.strptime(args.start_date, "%Y-%m-%d")
    end = datetime.strptime(args.end_date, "%Y-%m-%d")
    
    if start > end:
        print(f"Error: Start date ({args.start_date}) must be before or equal to end date ({args.end_date})")
        sys.exit(1)
    
    # Initialize appropriate scraper
    scraper_map = {
        'G2': G2Scraper,
        'Capterra': CapterraScraper,
        'TrustRadius': TrustRadiusScraper
    }
    
    scraper_class = scraper_map[args.source]
    
    print(f"Initializing {args.source} scraper for {args.company_name}...")
    print(f"Date range: {args.start_date} to {args.end_date}")
    print("-" * 60)
    
    try:
        scraper = scraper_class(
            company_name=args.company_name,
            start_date=args.start_date,
            end_date=args.end_date,
            profile_url=args.url
        )
        
        print("Starting scrape...")
        reviews = scraper.scrape()
        
        print(f"\nScraped {len(reviews)} reviews")
        print("Exporting to JSON...")
        
        filename = scraper.export_to_json(args.source)
        
        print(f"\nSuccess! Reviews exported to: {filename}")
        print(f"  Total reviews: {len(reviews)}")
        
    except ValueError as e:
        error_msg = str(e)
        if "not found" in error_msg.lower():
            print(f"\nError: Company '{args.company_name}' not found on {args.source}")
        elif "no reviews" in error_msg.lower():
            print(f"\nError: No reviews found for '{args.company_name}' in the date range {args.start_date} to {args.end_date}")
        else:
            print(f"\nError: {error_msg}")
        sys.exit(1)
        
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

