"""
Common scraping helper functions.
"""

import re
from bs4 import BeautifulSoup
from typing import List, Optional, Union


def extract_text(element, selectors: List[str]) -> Optional[str]:
    """
    Extract text from element using multiple selectors as fallbacks.
    
    Args:
        element: BeautifulSoup element to search in
        selectors: List of CSS selectors to try
        
    Returns:
        str: Extracted text or None if not found
    """
    for selector in selectors:
        elem = element.select_one(selector)
        if elem:
            text = elem.get_text(strip=True)
            if text:
                return text
    return None


def extract_rating(element) -> Optional[float]:
    """
    Extract rating from review element.
    
    Args:
        element: BeautifulSoup element containing rating
        
    Returns:
        float: Rating value or None if not found
    """
    # Try to find rating in various formats
    rating_selectors = [
        "[data-testid='rating']",
        ".rating",
        ".star-rating",
        "[class*='rating']",
        "[class*='star']",
        ".stars",
        "[data-rating]",
        "[data-score]"
    ]
    
    for selector in rating_selectors:
        rating_elem = element.select_one(selector)
        if rating_elem:
            # Try to get rating from data attribute
            rating = (rating_elem.get("data-rating") or 
                     rating_elem.get("data-score") or 
                     rating_elem.get("data-value"))
            if rating:
                try:
                    return float(rating)
                except (ValueError, TypeError):
                    pass
            
            # Try to extract numeric rating from text
            rating_text = rating_elem.get_text(strip=True)
            rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
            if rating_match:
                return float(rating_match.group(1))
            
            # Try to count stars
            stars = rating_elem.select("span, div, i, svg")
            if stars:
                filled_stars = len([s for s in stars if 
                                  "star" in s.get("class", []) or 
                                  "filled" in s.get("class", []) or
                                  "active" in s.get("class", [])])
                if filled_stars > 0:
                    return float(filled_stars)
    
    return None


def is_captcha_page(soup: BeautifulSoup) -> bool:
    """
    Check if the page contains CAPTCHA or anti-bot protection.
    
    Args:
        soup: BeautifulSoup object of the page
        
    Returns:
        bool: True if CAPTCHA detected, False otherwise
    """
    captcha_indicators = [
        "captcha-delivery.com",
        "datadome",
        "cloudflare",
        "challenge-platform",
        "anti-bot",
        "recaptcha",
        "hcaptcha",
        "turnstile",
        "access denied",
        "blocked",
        "robot",
        "bot detection"
    ]
    
    page_text = soup.get_text().lower()
    page_html = str(soup).lower()
    
    for indicator in captcha_indicators:
        if indicator in page_text or indicator in page_html:
            return True
    
    # Check for common CAPTCHA elements
    captcha_selectors = [
        "iframe[src*='recaptcha']",
        "div[class*='captcha']",
        "div[class*='recaptcha']",
        "div[class*='hcaptcha']",
        "div[class*='turnstile']",
        "div[class*='challenge']"
    ]
    
    for selector in captcha_selectors:
        if soup.select_one(selector):
            return True
    
    return False


def find_review_blocks(soup: BeautifulSoup, source: str = "generic") -> List:
    """
    Find review blocks using source-specific selectors.
    
    Args:
        soup: BeautifulSoup object of the page
        source: Source name for specific selectors
        
    Returns:
        list: List of review block elements
    """
    # Source-specific selectors
    source_selectors = {
        "g2": [
            "div[data-testid='review-card']",
            "div.paper__ReviewContent",
            "div.review-card",
            "article[data-testid='review']",
            "div[class*='review']",
            "article[class*='review']"
        ],
        "capterra": [
            "div[data-testid='review-card']",
            "div.review-card",
            "article.review",
            "div[class*='review']",
            "div[class*='Review']",
            "div[class*='reviewCard']"
        ],
        "trustpilot": [
            "article[data-service-review-card-hermes]",
            "article.styles_reviewCard__hcAvl",
            "article[class*='reviewCard']",
            "div[data-service-review-card-hermes]",
            "article[class*='review']",
            "div[class*='review']"
        ],
        "generic": [
            "div[data-testid='review-card']",
            "div.review-card",
            "article.review",
            "div[class*='review']",
            "article[class*='review']",
            "div[class*='Review']"
        ]
    }
    
    selectors = source_selectors.get(source.lower(), source_selectors["generic"])
    
    for selector in selectors:
        review_blocks = soup.select(selector)
        if review_blocks:
            return review_blocks
    
    return []


def extract_reviewer_info(element) -> dict:
    """
    Extract reviewer information from a review element.
    
    Args:
        element: BeautifulSoup element containing review
        
    Returns:
        dict: Reviewer information
    """
    reviewer_info = {}
    
    # Extract reviewer name
    name_selectors = [
        "[data-testid='reviewer-name']",
        ".reviewer-name",
        ".paper__ReviewerName",
        "span[data-testid='user-name']",
        ".user-name",
        ".author",
        "[data-service-review-author-name-hermes]",
        ".styles_reviewerName__"
    ]
    
    reviewer_info['name'] = extract_text(element, name_selectors)
    
    # Extract reviewer location
    location_selectors = [
        "[data-service-review-author-location-hermes]",
        ".reviewer-location",
        ".styles_reviewerLocation__",
        ".location",
        "[data-testid='reviewer-location']"
    ]
    
    reviewer_info['location'] = extract_text(element, location_selectors)
    
    # Extract verified status
    verified_selectors = [
        "[data-service-review-verified-hermes]",
        ".verified",
        ".styles_verified__",
        "[data-testid='verified']",
        ".verified-badge"
    ]
    
    verified_text = extract_text(element, verified_selectors)
    reviewer_info['verified'] = bool(verified_text)
    
    return reviewer_info


def extract_company_info(element) -> dict:
    """
    Extract company information from a review element.
    
    Args:
        element: BeautifulSoup element containing review
        
    Returns:
        dict: Company information
    """
    company_info = {}
    
    # Extract company size
    size_selectors = [
        ".company-size",
        "[data-testid='company-size']",
        ".organization-size",
        ".company-info"
    ]
    
    company_info['size'] = extract_text(element, size_selectors)
    
    # Extract industry
    industry_selectors = [
        ".industry",
        "[data-testid='industry']",
        ".company-industry",
        ".sector"
    ]
    
    company_info['industry'] = extract_text(element, industry_selectors)
    
    return company_info
