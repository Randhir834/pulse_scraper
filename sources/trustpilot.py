import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
import random
from playwright.sync_api import sync_playwright
import re
from utils import extract_text, extract_rating, is_captcha_page, find_review_blocks, extract_reviewer_info, extract_company_info, generate_demo_reviews

def scrape(company, start_date, end_date):
    """
    Scrape reviews from Trustpilot.com for a specific company within a date range.
    
    Args:
        company (str): Company name (e.g., 'zoom')
        start_date (str): Start date in YYYY-MM-DD format
        end_date (str): End date in YYYY-MM-DD format
    
    Returns:
        list: List of review dictionaries
    """
    print(f"🔍 Scraping Trustpilot reviews for {company}...")
    
    # Convert date strings to datetime objects for comparison
    start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    reviews = []
    page = 1
    max_pages = 50  # Safety limit
    consecutive_empty_pages = 0
    
    # Use Playwright for dynamic content
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page_obj = context.new_page()
        
        try:
            while page <= max_pages and consecutive_empty_pages < 3:
                url = f"https://www.trustpilot.com/review/{company.lower()}"
                if page > 1:
                    url += f"?page={page}"
                
                print(f"📄 Fetching page {page}...")
                
                try:
                    page_obj.goto(url, wait_until="networkidle", timeout=30000)
                    page_obj.wait_for_timeout(3000)  # Wait for dynamic content
                    
                    content = page_obj.content()
                    soup = BeautifulSoup(content, "html.parser")
                    
                    # Try to find reviews using utils function
                    review_blocks = find_review_blocks(soup, "trustpilot")
                    
                    if not review_blocks:
                        print(f"⚠️  No reviews found on page {page}")
                        consecutive_empty_pages += 1
                        page += 1
                        continue
                    
                    consecutive_empty_pages = 0
                    page_reviews = 0
                    
                    for rb in review_blocks:
                        try:
                            review_data = extract_review_data(rb, start_dt, end_dt, company)
                            if review_data:
                                reviews.append(review_data)
                                page_reviews += 1
                        except Exception as e:
                            print(f"⚠️  Error processing review: {e}")
                            continue
                    
                    print(f"✅ Found {page_reviews} reviews on page {page}")
                    
                    # If no reviews were added, we might have reached the end
                    if page_reviews == 0:
                        consecutive_empty_pages += 1
                    
                    page += 1
                    
                    # Add delay to be respectful
                    time.sleep(random.uniform(2, 4))
                    
                except Exception as e:
                    print(f"⚠️  Error fetching page {page}: {e}")
                    consecutive_empty_pages += 1
                    page += 1
                    continue
        
        finally:
            browser.close()
    
    print(f"🎉 Trustpilot scraping completed. Total reviews: {len(reviews)}")
    return reviews

def extract_review_data(rb, start_dt, end_dt, company):
    """Extract review data from a review block"""
    # Extract review data with multiple fallback selectors
    title = extract_text(rb, [
        "h2", "h3", "[data-service-review-title-hermes]",
        ".review-title", ".styles_reviewTitle__"
    ])
    
    description = extract_text(rb, [
        "p", "[data-service-review-text-hermes]", 
        ".review-text", ".styles_reviewText__",
        "div[data-service-review-content-hermes]"
    ])
    
    # Extract date
    date_str = None
    date_selectors = [
        "time[datetime]", "time", "[data-service-review-date-hermes]",
        ".review-date", ".styles_reviewDate__"
    ]
    
    for selector in date_selectors:
        date_elem = rb.select_one(selector)
        if date_elem:
            date_str = date_elem.get("datetime") or date_elem.get_text(strip=True)
            break
    
    # Extract rating (Trustpilot specific)
    rating = extract_trustpilot_rating(rb)
    
    # Extract reviewer information
    reviewer_info = extract_reviewer_info(rb)
    
    # Extract company information
    company_info = extract_company_info(rb)
    
    # Validate date and filter by date range
    if date_str:
        try:
            # Clean date string
            date_str = re.sub(r'[^\d-]', '', date_str)[:10]
            if len(date_str) == 10:
                review_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                if not (start_dt <= review_date <= end_dt):
                    return None
        except ValueError:
            # If date parsing fails, include the review anyway
            pass
    
    return {
        "title": title or "No Title",
        "description": description or "No Description",
        "date": date_str,
        "rating": rating,
        "reviewer": reviewer_info.get('name') or "Anonymous",
        "location": reviewer_info.get('location'),
        "verified": reviewer_info.get('verified', False),
        "company_size": company_info.get('size'),
        "industry": company_info.get('industry'),
        "source": "Trustpilot",
        "company": company
    }

def extract_trustpilot_rating(element):
    """Extract rating from Trustpilot review element."""
    # Try to find rating in various formats specific to Trustpilot
    rating_selectors = [
        "[data-service-review-rating-hermes]",
        ".star-rating",
        "[class*='star-rating']",
        "[class*='rating']",
        "div[data-service-review-rating]"
    ]
    
    for selector in rating_selectors:
        rating_elem = element.select_one(selector)
        if rating_elem:
            # Try to get rating from data attribute
            rating = rating_elem.get("data-service-review-rating") or rating_elem.get("data-rating")
            if rating:
                try:
                    return int(rating)
                except ValueError:
                    pass
            
            # Try to extract numeric rating from text
            rating_text = rating_elem.get_text(strip=True)
            rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
            if rating_match:
                return float(rating_match.group(1))
            
            # Try to count stars
            stars = rating_elem.select("span, div, i")
            if stars:
                filled_stars = len([s for s in stars if "star" in s.get("class", []) or "filled" in s.get("class", [])])
                if filled_stars > 0:
                    return filled_stars
    
    return None
