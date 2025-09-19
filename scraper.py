import argparse
import json
import os
import sys
from datetime import datetime
from sources import g2, capterra, trustpilot
from utils import validate_review_data, clean_review_data, filter_reviews_by_date, generate_demo_reviews

def validate_date(date_string):
    """Validate date format and return datetime object."""
    try:
        return datetime.strptime(date_string, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date format: {date_string}. Use YYYY-MM-DD format.")

def validate_date_range(start_date, end_date):
    """Validate that start_date is before end_date."""
    if start_date >= end_date:
        raise ValueError("Start date must be before end date.")

def main():
    parser = argparse.ArgumentParser(
        description="Scrape SaaS reviews from multiple sources.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scraper.py --company zoom --start_date 2023-01-01 --end_date 2023-12-31 --source g2
  python scraper.py --company slack --start_date 2023-01-01 --end_date 2023-03-31 --source capterra
  python scraper.py --company microsoft-teams --start_date 2023-01-01 --end_date 2023-12-31 --source trustpilot
        """
    )
    parser.add_argument("--company", required=True, help="Company name (e.g., zoom, slack, microsoft-teams)")
    parser.add_argument("--start_date", required=True, help="Start date in YYYY-MM-DD format")
    parser.add_argument("--end_date", required=True, help="End date in YYYY-MM-DD format")
    parser.add_argument("--source", required=True, choices=["g2", "capterra", "trustpilot"], 
                       help="Review source (g2, capterra, or trustpilot)")
    parser.add_argument("--output_dir", default="output", help="Output directory for JSON files (default: output)")
    parser.add_argument("--demo_fallback", action="store_true", 
                       help="Generate demo data when scraping fails")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")

    args = parser.parse_args()

    try:
        # Validate inputs
        start_date = validate_date(args.start_date)
        end_date = validate_date(args.end_date)
        validate_date_range(start_date, end_date)

        print(f"🔍 Scraping reviews for '{args.company}' from {args.source}")
        print(f"📅 Date range: {args.start_date} to {args.end_date}")
        if args.verbose:
            print(f"📁 Output directory: {args.output_dir}")

        # Scrape based on source
        reviews = []
        try:
            if args.source == "g2":
                reviews = g2.scrape(args.company, args.start_date, args.end_date)
            elif args.source == "capterra":
                reviews = capterra.scrape(args.company, args.start_date, args.end_date)
            elif args.source == "trustpilot":
                reviews = trustpilot.scrape(args.company, args.start_date, args.end_date)
        except Exception as e:
            print(f"⚠️  Scraping failed: {e}")
            if args.demo_fallback:
                print("🔄 Generating demo data as fallback...")
                reviews = generate_demo_reviews(args.company, args.start_date, args.end_date, args.source.upper())
            else:
                print("💡 Use --demo_fallback to generate demo data when scraping fails")
                return 1

        # Clean and validate reviews
        if reviews:
            print(f"🧹 Cleaning and validating {len(reviews)} reviews...")
            cleaned_reviews = []
            for review in reviews:
                cleaned_review = clean_review_data(review)
                if validate_review_data(cleaned_review):
                    cleaned_reviews.append(cleaned_review)
                elif args.verbose:
                    print(f"⚠️  Skipping invalid review: {review.get('title', 'No title')}")
            
            # Filter by date range
            filtered_reviews = filter_reviews_by_date(cleaned_reviews, args.start_date, args.end_date)
            reviews = filtered_reviews

        # Ensure output directory exists
        os.makedirs(args.output_dir, exist_ok=True)

        # Save JSON with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{args.output_dir}/{args.company}_{args.source}_{timestamp}.json"
        
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(reviews, f, indent=4, ensure_ascii=False)

        print(f"✅ Successfully processed {len(reviews)} reviews")
        print(f"💾 Saved to: {filename}")
        
        if args.verbose and reviews:
            print("\n📊 Review Summary:")
            print(f"   • Total reviews: {len(reviews)}")
            ratings = [r.get('rating') for r in reviews if r.get('rating')]
            if ratings:
                avg_rating = sum(ratings) / len(ratings)
                print(f"   • Average rating: {avg_rating:.1f}/5.0")
            print(f"   • Date range: {min(r.get('date', '') for r in reviews if r.get('date'))} to {max(r.get('date', '') for r in reviews if r.get('date'))}")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    return 0

if __name__ == "__main__":
    main()
