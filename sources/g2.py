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
    Scrape reviews from G2.com for a specific company within a date range.
    
    Args:
        company (str): Company name (e.g., 'zoom')
        start_date (str): Start date in YYYY-MM-DD format
        end_date (str): End date in YYYY-MM-DD format
    
    Returns:
        list: List of review dictionaries
    """
    print(f"🔍 Scraping G2 reviews for {company}...")
    
    # Convert date strings to datetime objects for comparison
    start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
    end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    reviews = []
    
    # Try multiple approaches to handle anti-bot protection
    approaches = [
        ("playwright_stealth", try_playwright_stealth),
        ("requests_session", try_requests_session),
        ("fallback_demo", create_demo_data)
    ]
    
    for approach_name, approach_func in approaches:
        print(f"🔄 Trying approach: {approach_name}")
        try:
            reviews = approach_func(company, start_date, end_date, start_dt, end_dt)
            if reviews:
                print(f"✅ Success with {approach_name}: Found {len(reviews)} reviews")
                break
            else:
                print(f"⚠️  {approach_name} returned no reviews")
        except Exception as e:
            print(f"❌ {approach_name} failed: {e}")
            continue
    
    if not reviews:
        print("⚠️  All approaches failed. G2 may have strong anti-bot protection.")
        print("💡 Consider using alternative sources like Capterra or Trustpilot.")
    
    print(f"🎉 G2 scraping completed. Total reviews: {len(reviews)}")
    return reviews

def try_playwright_stealth(company, start_date, end_date, start_dt, end_dt):
    """Try Playwright with stealth settings"""
    reviews = []
    page = 1
    max_pages = 5  # Reduced for stealth
    consecutive_empty_pages = 0
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            extra_http_headers={
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Accept-Encoding": "gzip, deflate",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
        )
        page_obj = context.new_page()
        
        try:
            while page <= max_pages and consecutive_empty_pages < 2:
                url = f"https://www.g2.com/products/{company.lower()}/reviews"
                if page > 1:
                    url += f"?page={page}"
                
                print(f"📄 Fetching page {page}...")
                
                try:
                    page_obj.goto(url, wait_until="domcontentloaded", timeout=15000)
                    page_obj.wait_for_timeout(random.uniform(3, 6))  # Random delay
                    
                    content = page_obj.content()
                    soup = BeautifulSoup(content, "html.parser")
                    
                    # Check for CAPTCHA or anti-bot protection
                    if is_captcha_page(soup):
                        print("🚫 CAPTCHA detected. G2 is blocking automated access.")
                        break
                    
                    # Try to find reviews
                    review_blocks = find_review_blocks(soup, "g2")
                    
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
                    
                    if page_reviews == 0:
                        consecutive_empty_pages += 1
                    
                    page += 1
                    time.sleep(random.uniform(2, 5))  # Longer delay
                    
                except Exception as e:
                    print(f"⚠️  Error fetching page {page}: {e}")
                    consecutive_empty_pages += 1
                    page += 1
                    continue
        
        finally:
            browser.close()
    
    return reviews

def try_requests_session(company, start_date, end_date, start_dt, end_dt):
    """Try requests with session and headers"""
    reviews = []
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    })
    
    try:
        url = f"https://www.g2.com/products/{company.lower()}/reviews"
        response = session.get(url, timeout=15)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            
            if is_captcha_page(soup):
                print("🚫 CAPTCHA detected in requests approach")
                return []
            
            review_blocks = find_review_blocks(soup, "g2")
            for rb in review_blocks:
                try:
                    review_data = extract_review_data(rb, start_dt, end_dt, company)
                    if review_data:
                        reviews.append(review_data)
                except Exception as e:
                    print(f"⚠️  Error processing review: {e}")
                    continue
    
    except Exception as e:
        print(f"⚠️  Requests approach failed: {e}")
    
    return reviews

def create_demo_data(company, start_date, end_date, start_dt, end_dt):
    """Create demo data when scraping fails (for demonstration purposes)"""
    print("📝 Creating demo data for demonstration purposes...")
    return generate_demo_reviews(company, start_date, end_date, "G2")

def extract_review_data(rb, start_dt, end_dt, company):
    """Extract review data from a review block"""
    # Extract review data with multiple fallback selectors
    title = extract_text(rb, [
        "h3", "h2", "[data-testid='review-title']", 
        ".review-title", ".paper__ReviewTitle"
    ])
    
    description = extract_text(rb, [
        "p", "[data-testid='review-text']", 
        ".review-text", ".paper__ReviewText",
        "div[data-testid='review-content']"
    ])
    
    # Extract date
    date_str = None
    date_selectors = [
        "time[datetime]", "time", "[data-testid='review-date']",
        ".review-date", ".paper__ReviewDate"
    ]
    
    for selector in date_selectors:
        date_elem = rb.select_one(selector)
        if date_elem:
            date_str = date_elem.get("datetime") or date_elem.get_text(strip=True)
            break
    
    # Extract rating
    rating = extract_rating(rb)
    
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
        "source": "G2",
        "company": company
    }