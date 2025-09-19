"""
Demo data generation for when scraping is blocked.
"""

from datetime import datetime, timedelta
import random
from typing import List, Dict, Any


def generate_demo_reviews(company: str, start_date: str, end_date: str, source: str = "G2") -> List[Dict[str, Any]]:
    """
    Generate realistic demo reviews for demonstration purposes.
    
    Args:
        company: Company name
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        source: Source platform name
        
    Returns:
        list: List of demo review dictionaries
    """
    # Parse dates
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
    except ValueError:
        return []
    
    # Generate reviews based on company type
    company_templates = get_company_templates(company)
    
    reviews = []
    num_reviews = random.randint(8, 15)  # Generate 8-15 reviews
    
    for i in range(num_reviews):
        # Generate random date within range
        days_diff = (end_dt - start_dt).days
        random_days = random.randint(0, days_diff)
        review_date = start_dt + timedelta(days=random_days)
        
        # Select random template
        template = random.choice(company_templates)
        
        # Generate review
        review = {
            "title": generate_title(template, company),
            "description": generate_description(template, company),
            "date": review_date.strftime("%Y-%m-%d"),
            "rating": generate_rating(),
            "reviewer": generate_reviewer_name(),
            "source": source,
            "company": company
        }
        
        # Add source-specific fields
        if source.lower() == "trustpilot":
            review.update({
                "location": generate_location(),
                "verified": random.choice([True, False])
            })
        elif source.lower() == "capterra":
            review.update({
                "company_info": generate_company_info()
            })
        
        reviews.append(review)
    
    return reviews


def get_company_templates(company: str) -> List[Dict[str, Any]]:
    """
    Get review templates based on company type.
    
    Args:
        company: Company name
        
    Returns:
        list: List of review templates
    """
    company_lower = company.lower()
    
    # Video conferencing companies
    if any(term in company_lower for term in ['zoom', 'teams', 'meet', 'webex', 'gotomeeting']):
        return [
            {
                "category": "video_conferencing",
                "titles": [
                    "Great video quality and reliability",
                    "Perfect for remote meetings",
                    "Easy to use and intuitive",
                    "Excellent for team collaboration",
                    "Reliable video conferencing solution"
                ],
                "descriptions": [
                    "The video quality is crystal clear and the interface is very user-friendly. Perfect for our remote team meetings.",
                    "We've been using this for over a year and it's been incredibly reliable. Great for client calls and internal meetings.",
                    "The screen sharing feature works flawlessly and the audio quality is excellent. Highly recommend for any business.",
                    "Easy to set up and use. The mobile app works great too. Perfect for our distributed team.",
                    "The breakout rooms feature is fantastic for larger meetings. Overall very satisfied with the service."
                ]
            }
        ]
    
    # Communication/Slack companies
    elif any(term in company_lower for term in ['slack', 'teams', 'discord', 'mattermost']):
        return [
            {
                "category": "communication",
                "titles": [
                    "Great team communication tool",
                    "Perfect for remote collaboration",
                    "Excellent integration capabilities",
                    "Streamlined our team communication",
                    "Love the channel organization"
                ],
                "descriptions": [
                    "This has revolutionized how our team communicates. The channel organization is perfect and integrations work seamlessly.",
                    "We've tried many communication tools but this one stands out. The search functionality is amazing.",
                    "Great for keeping everyone in the loop. The file sharing and integration with other tools is excellent.",
                    "The mobile app is fantastic and keeps us connected even when away from the office. Highly recommend.",
                    "Perfect balance of professional and casual communication. The emoji reactions add a nice touch."
                ]
            }
        ]
    
    # CRM/Sales companies
    elif any(term in company_lower for term in ['salesforce', 'hubspot', 'pipedrive', 'zoho']):
        return [
            {
                "category": "crm",
                "titles": [
                    "Comprehensive CRM solution",
                    "Great for sales pipeline management",
                    "Excellent reporting capabilities",
                    "Perfect for customer relationship management",
                    "Streamlined our sales process"
                ],
                "descriptions": [
                    "This CRM has everything we need to manage our sales pipeline effectively. The reporting features are outstanding.",
                    "We've seen a significant improvement in our sales process since implementing this. The automation features are great.",
                    "The interface is intuitive and the customization options are extensive. Perfect for our growing business.",
                    "Great integration with our other tools. The lead tracking and follow-up reminders are very helpful.",
                    "The mobile app allows us to manage contacts on the go. Overall very satisfied with the functionality."
                ]
            }
        ]
    
    # Project management companies
    elif any(term in company_lower for term in ['asana', 'trello', 'monday', 'jira', 'notion']):
        return [
            {
                "category": "project_management",
                "titles": [
                    "Excellent project management tool",
                    "Great for team collaboration",
                    "Perfect for task organization",
                    "Streamlined our workflow",
                    "Love the visual interface"
                ],
                "descriptions": [
                    "This tool has transformed how we manage projects. The visual interface makes it easy to track progress.",
                    "Great for keeping everyone on the same page. The notification system ensures nothing falls through the cracks.",
                    "The template system saves us so much time. Perfect for recurring projects and processes.",
                    "Excellent integration with other tools we use. The mobile app is very functional too.",
                    "The reporting features give us great insights into team productivity. Highly recommend for any team."
                ]
            }
        ]
    
    # Generic templates
    else:
        return [
            {
                "category": "generic",
                "titles": [
                    "Great software solution",
                    "Perfect for our business needs",
                    "Excellent customer support",
                    "Easy to use and implement",
                    "Highly recommend this product"
                ],
                "descriptions": [
                    "This software has been a game-changer for our business. The features are exactly what we needed.",
                    "Implementation was smooth and the support team was very helpful throughout the process.",
                    "The interface is intuitive and the learning curve was minimal. Great value for money.",
                    "We've been using this for several months now and it's been very reliable. No complaints.",
                    "The customization options are extensive and the integration with our existing tools works perfectly."
                ]
            }
        ]


def generate_title(template: Dict[str, Any], company: str) -> str:
    """Generate a review title from template."""
    return random.choice(template["titles"])


def generate_description(template: Dict[str, Any], company: str) -> str:
    """Generate a review description from template."""
    return random.choice(template["descriptions"])


def generate_rating() -> float:
    """Generate a realistic rating."""
    # Weight towards higher ratings (more realistic)
    weights = [0.05, 0.1, 0.15, 0.25, 0.45]  # 1-5 stars
    ratings = [1.0, 2.0, 3.0, 4.0, 5.0]
    return random.choices(ratings, weights=weights)[0]


def generate_reviewer_name() -> str:
    """Generate a realistic reviewer name."""
    first_names = [
        "John", "Sarah", "Mike", "Emily", "David", "Lisa", "Chris", "Jennifer",
        "Alex", "Maria", "James", "Jessica", "Robert", "Ashley", "Michael", "Amanda",
        "William", "Stephanie", "Richard", "Nicole", "Joseph", "Elizabeth", "Thomas", "Helen"
    ]
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
        "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White"
    ]
    
    return f"{random.choice(first_names)} {random.choice(last_names)}"


def generate_location() -> str:
    """Generate a realistic location."""
    locations = [
        "New York, NY", "Los Angeles, CA", "Chicago, IL", "Houston, TX", "Phoenix, AZ",
        "Philadelphia, PA", "San Antonio, TX", "San Diego, CA", "Dallas, TX", "San Jose, CA",
        "Austin, TX", "Jacksonville, FL", "Fort Worth, TX", "Columbus, OH", "Charlotte, NC",
        "San Francisco, CA", "Indianapolis, IN", "Seattle, WA", "Denver, CO", "Washington, DC"
    ]
    return random.choice(locations)


def generate_company_info() -> str:
    """Generate company information."""
    company_sizes = [
        "1-10 employees", "11-50 employees", "51-200 employees", 
        "201-500 employees", "501-1000 employees", "1000+ employees"
    ]
    industries = [
        "Technology", "Healthcare", "Finance", "Education", "Retail",
        "Manufacturing", "Consulting", "Real Estate", "Marketing", "Non-profit"
    ]
    
    return f"{random.choice(company_sizes)} • {random.choice(industries)}"
