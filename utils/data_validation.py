"""
Data validation and cleaning utilities.
"""

import re
from datetime import datetime
from typing import Dict, Any, Optional, List


def validate_review_data(review: Dict[str, Any]) -> bool:
    """
    Validate that a review dictionary contains required fields.
    
    Args:
        review: Dictionary containing review data
        
    Returns:
        bool: True if review is valid, False otherwise
    """
    required_fields = ['title', 'description', 'date', 'source', 'company']
    
    for field in required_fields:
        if field not in review or not review[field]:
            return False
    
    # Validate date format
    if not is_valid_date(review['date']):
        return False
    
    return True


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text to clean
        
    Returns:
        str: Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Remove common HTML entities
    html_entities = {
        '&amp;': '&',
        '&lt;': '<',
        '&gt;': '>',
        '&quot;': '"',
        '&#39;': "'",
        '&nbsp;': ' '
    }
    
    for entity, replacement in html_entities.items():
        text = text.replace(entity, replacement)
    
    return text


def normalize_date(date_str: str) -> Optional[str]:
    """
    Normalize date string to YYYY-MM-DD format.
    
    Args:
        date_str: Date string in various formats
        
    Returns:
        str: Normalized date string or None if invalid
    """
    if not date_str:
        return None
    
    # Common date formats to try
    date_formats = [
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %B %Y",
        "%d %b %Y"
    ]
    
    # Clean the date string
    date_str = re.sub(r'[^\d\w\s\-/]', '', str(date_str)).strip()
    
    for fmt in date_formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            return parsed_date.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    # Try to extract date from text
    date_patterns = [
        r'(\d{4})-(\d{1,2})-(\d{1,2})',
        r'(\d{1,2})/(\d{1,2})/(\d{4})',
        r'(\d{1,2})-(\d{1,2})-(\d{4})'
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, date_str)
        if match:
            try:
                if pattern == r'(\d{4})-(\d{1,2})-(\d{1,2})':
                    year, month, day = match.groups()
                else:
                    month, day, year = match.groups()
                
                parsed_date = datetime(int(year), int(month), int(day))
                return parsed_date.strftime("%Y-%m-%d")
            except ValueError:
                continue
    
    return None


def is_valid_date(date_str: str) -> bool:
    """
    Check if a date string is valid.
    
    Args:
        date_str: Date string to validate
        
    Returns:
        bool: True if date is valid, False otherwise
    """
    if not date_str:
        return False
    
    normalized = normalize_date(date_str)
    return normalized is not None


def clean_review_data(review: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clean and normalize all text fields in a review.
    
    Args:
        review: Review dictionary to clean
        
    Returns:
        dict: Cleaned review dictionary
    """
    cleaned_review = review.copy()
    
    # Clean text fields
    text_fields = ['title', 'description', 'reviewer', 'location', 'company_info']
    for field in text_fields:
        if field in cleaned_review and cleaned_review[field]:
            cleaned_review[field] = clean_text(cleaned_review[field])
    
    # Normalize date
    if 'date' in cleaned_review and cleaned_review['date']:
        cleaned_review['date'] = normalize_date(cleaned_review['date'])
    
    # Clean rating
    if 'rating' in cleaned_review and cleaned_review['rating']:
        try:
            rating = float(cleaned_review['rating'])
            # Ensure rating is between 0 and 5
            cleaned_review['rating'] = max(0, min(5, rating))
        except (ValueError, TypeError):
            cleaned_review['rating'] = None
    
    return cleaned_review


def filter_reviews_by_date(reviews: List[Dict[str, Any]], start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """
    Filter reviews by date range.
    
    Args:
        reviews: List of review dictionaries
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        
    Returns:
        list: Filtered list of reviews
    """
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        return reviews
    
    filtered_reviews = []
    
    for review in reviews:
        if 'date' not in review or not review['date']:
            continue
        
        normalized_date = normalize_date(review['date'])
        if not normalized_date:
            continue
        
        try:
            review_date = datetime.strptime(normalized_date, "%Y-%m-%d").date()
            if start_dt <= review_date <= end_dt:
                filtered_reviews.append(review)
        except ValueError:
            continue
    
    return filtered_reviews
