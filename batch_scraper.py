#!/usr/bin/env python3
"""
Batch scraper for processing multiple companies and sources.
"""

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

def scrape_company(company, start_date, end_date, source, output_dir, demo_fallback=False, verbose=False):
    """
    Scrape reviews for a single company from a single source.
    
    Args:
        company: Company name
        start_date: Start date string
        end_date: End date string
        source: Source name
        output_dir: Output directory
        demo_fallback: Whether to use demo data on failure
        verbose: Whether to enable verbose output
        
    Returns:
        dict: Results summary
    """
    result = {
        "company": company,
        "source": source,
        "success": False,
        "reviews_count": 0,
        "filename": None,
        "error": None
    }
    
    try:
        if verbose:
            print(f"🔍 Scraping {company} from {source}...")
        
        # Scrape based on source
        reviews = []
        try:
            if source == "g2":
                reviews = g2.scrape(company, start_date, end_date)
            elif source == "capterra":
                reviews = capterra.scrape(company, start_date, end_date)
            elif source == "trustpilot":
                reviews = trustpilot.scrape(company, start_date, end_date)
        except Exception as e:
            if verbose:
                print(f"⚠️  Scraping failed for {company} from {source}: {e}")
            if demo_fallback:
                if verbose:
                    print("🔄 Generating demo data as fallback...")
                reviews = generate_demo_reviews(company, start_date, end_date, source.upper())
            else:
                result["error"] = str(e)
                return result

        # Clean and validate reviews
        if reviews:
            if verbose:
                print(f"🧹 Cleaning and validating {len(reviews)} reviews...")
            cleaned_reviews = []
            for review in reviews:
                cleaned_review = clean_review_data(review)
                if validate_review_data(cleaned_review):
                    cleaned_reviews.append(cleaned_review)
                elif verbose:
                    print(f"⚠️  Skipping invalid review: {review.get('title', 'No title')}")
            
            # Filter by date range
            filtered_reviews = filter_reviews_by_date(cleaned_reviews, start_date, end_date)
            reviews = filtered_reviews

        # Save results
        if reviews:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{output_dir}/{company}_{source}_{timestamp}.json"
            
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(reviews, f, indent=4, ensure_ascii=False)
            
            result["success"] = True
            result["reviews_count"] = len(reviews)
            result["filename"] = filename
            
            if verbose:
                print(f"✅ {company} from {source}: {len(reviews)} reviews saved to {filename}")
        else:
            result["error"] = "No reviews found"
            if verbose:
                print(f"⚠️  No reviews found for {company} from {source}")

    except Exception as e:
        result["error"] = str(e)
        if verbose:
            print(f"❌ Error processing {company} from {source}: {e}")

    return result

def main():
    parser = argparse.ArgumentParser(
        description="Batch scrape SaaS reviews from multiple sources and companies.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape multiple companies from G2
  python batch_scraper.py --companies zoom,slack,teams --start_date 2023-01-01 --end_date 2023-12-31 --sources g2

  # Scrape one company from all sources
  python batch_scraper.py --companies zoom --start_date 2023-01-01 --end_date 2023-12-31 --sources g2,capterra,trustpilot

  # Use config file
  python batch_scraper.py --config config.json

Config file format (config.json):
{
  "companies": ["zoom", "slack", "teams"],
  "sources": ["g2", "capterra", "trustpilot"],
  "start_date": "2023-01-01",
  "end_date": "2023-12-31",
  "output_dir": "output",
  "demo_fallback": true,
  "verbose": true
}
        """
    )
    
    # Input options
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--companies", help="Comma-separated list of company names")
    group.add_argument("--config", help="Path to JSON config file")
    
    parser.add_argument("--start_date", help="Start date in YYYY-MM-DD format")
    parser.add_argument("--end_date", help="End date in YYYY-MM-DD format")
    parser.add_argument("--sources", help="Comma-separated list of sources (g2,capterra,trustpilot)")
    parser.add_argument("--output_dir", default="output", help="Output directory for JSON files")
    parser.add_argument("--demo_fallback", action="store_true", help="Generate demo data when scraping fails")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")
    parser.add_argument("--summary", action="store_true", help="Generate summary report")

    args = parser.parse_args()

    try:
        # Load configuration
        if args.config:
            with open(args.config, 'r') as f:
                config = json.load(f)
            companies = config.get("companies", [])
            sources = config.get("sources", ["g2", "capterra", "trustpilot"])
            start_date = config.get("start_date")
            end_date = config.get("end_date")
            output_dir = config.get("output_dir", "output")
            demo_fallback = config.get("demo_fallback", False)
            verbose = config.get("verbose", False)
        else:
            companies = [c.strip() for c in args.companies.split(",")]
            sources = [s.strip() for s in args.sources.split(",")]
            start_date = args.start_date
            end_date = args.end_date
            output_dir = args.output_dir
            demo_fallback = args.demo_fallback
            verbose = args.verbose

        # Validate inputs
        if not start_date or not end_date:
            raise ValueError("Start date and end date are required")
        
        start_dt = validate_date(start_date)
        end_dt = validate_date(end_date)
        validate_date_range(start_dt, end_dt)

        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)

        print(f"🚀 Starting batch scraping...")
        print(f"📅 Date range: {start_date} to {end_date}")
        print(f"🏢 Companies: {', '.join(companies)}")
        print(f"📊 Sources: {', '.join(sources)}")
        print(f"📁 Output directory: {output_dir}")
        if demo_fallback:
            print("🔄 Demo fallback enabled")
        print()

        # Process all combinations
        results = []
        total_combinations = len(companies) * len(sources)
        current = 0

        for company in companies:
            for source in sources:
                current += 1
                if verbose:
                    print(f"📊 Progress: {current}/{total_combinations}")
                
                result = scrape_company(
                    company, start_date, end_date, source, 
                    output_dir, demo_fallback, verbose
                )
                results.append(result)
                
                if verbose:
                    print()

        # Generate summary
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        total_reviews = sum(r["reviews_count"] for r in successful)

        print("=" * 60)
        print("📊 BATCH SCRAPING SUMMARY")
        print("=" * 60)
        print(f"✅ Successful: {len(successful)}/{len(results)}")
        print(f"❌ Failed: {len(failed)}/{len(results)}")
        print(f"📝 Total reviews: {total_reviews}")
        print()

        if successful:
            print("✅ SUCCESSFUL SCRAPES:")
            for result in successful:
                print(f"   • {result['company']} from {result['source']}: {result['reviews_count']} reviews")
                if result['filename']:
                    print(f"     Saved to: {result['filename']}")
            print()

        if failed:
            print("❌ FAILED SCRAPES:")
            for result in failed:
                print(f"   • {result['company']} from {result['source']}: {result['error']}")
            print()

        # Save summary report
        if args.summary:
            summary_file = f"{output_dir}/batch_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(summary_file, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "total_combinations": len(results),
                    "successful": len(successful),
                    "failed": len(failed),
                    "total_reviews": total_reviews,
                    "results": results
                }, f, indent=4, ensure_ascii=False)
            print(f"📄 Summary report saved to: {summary_file}")

        return 0 if not failed else 1

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
