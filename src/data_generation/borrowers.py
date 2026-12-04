"""Synthetic borrower generation for the Indian MSME portfolio."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config


# ---------------------------------------------------------------------------
# Name-building vocabulary (all fictional)
# ---------------------------------------------------------------------------
_FIRST_NAMES = [
    "Amit", "Priya", "Rajesh", "Sunita", "Vikram", "Anita", "Suresh", "Meena",
    "Rahul", "Kavita", "Arjun", "Lakshmi", "Deepak", "Pooja", "Ramesh", "Sneha",
    "Manoj", "Rekha", "Sanjay", "Nisha", "Kiran", "Divya", "Ajay", "Ritu",
    "Vijay", "Anjali", "Prakash", "Geeta", "Naveen", "Shalini", "Harish", "Bhavna",
]

_LAST_NAMES = [
    "Sharma", "Patel", "Iyer", "Reddy", "Gupta", "Mehta", "Verma", "Naidu",
    "Kulkarni", "Chopra", "Rao", "Das", "Bose", "Menon", "Joshi", "Nair",
    "Agarwal", "Singh", "Khan", "Pillai", "Shetty", "Gowda", "Jain", "Deshmukh",
]

_BUSINESS_WORDS = [
    "Enterprises", "Traders", "Industries", "Agro", "Exports", "Manufacturing",
    "Textiles", "Foods", "Tradelink", "Engineering", "Associates", "Corporation",
    "Chemicals", "Distributors", "Works", "Mills", "Trading Co.",
]

_DISTRICTS = {
    "Maharashtra": ["Mumbai", "Pune", "Nagpur", "Nashik", "Aurangabad"],
    "Gujarat": ["Ahmedabad", "Surat", "Rajkot", "Vadodara"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Salem", "Tiruppur"],
    "Karnataka": ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Varanasi", "Agra", "Noida"],
    "Delhi": ["New Delhi", "West Delhi", "South Delhi"],
    "West Bengal": ["Kolkata", "Howrah", "Asansol", "Siliguri"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota"],
    "Telangana": ["Hyderabad", "Warangal", "Karimnagar"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar"],
    "Haryana": ["Gurugram", "Faridabad", "Panipat"],
    "Madhya Pradesh": ["Indore", "Bhopal", "Gwalior", "Jabalpur"],
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Guntur"],
    "Kerala": ["Kochi", "Thiruvananthapuram", "Kozhikode"],
}

_STATE_POPULATION_WEIGHTS = {
    "Maharashtra": 0.14, "Gujarat": 0.10, "Tamil Nadu": 0.10, "Karnataka": 0.09,
    "Uttar Pradesh": 0.12, "Delhi": 0.06, "West Bengal": 0.06, "Rajasthan": 0.06,
    "Telangana": 0.06, "Punjab": 0.04, "Haryana": 0.04, "Madhya Pradesh": 0.05,
    "Andhra Pradesh": 0.05, "Kerala": 0.03,
}


def generate_borrowers(n: int, rng: np.random.Generator) -> pd.DataFrame:
    """Generate a synthetic borrower table (one row per borrower)."""
    states = np.array(config.STATES)
    state_p = np.array([_STATE_POPULATION_WEIGHTS[s] for s in states])
    state_p = state_p / state_p.sum()

    state_draw = rng.choice(states, size=n, p=state_p)
    district_draw = np.array([
        rng.choice(_DISTRICTS[s]) for s in state_draw
    ])

    # Enterprise category: skewed to Micro (majority of Indian MSMEs).
    enterprise = rng.choice(
        config.ENTERPRISE_CATEGORIES, size=n, p=[0.72, 0.22, 0.06]
    )

    # Registration type correlated with enterprise category for coherence.
    def _registration(cat):
        if cat == "Micro":
            return rng.choice(
                config.REGISTRATION_TYPES, p=[0.42, 0.20, 0.05, 0.03, 0.05, 0.25]
            )
        if cat == "Small":
            return rng.choice(
                config.REGISTRATION_TYPES, p=[0.30, 0.25, 0.15, 0.10, 0.10, 0.10]
            )
        return rng.choice(
            config.REGISTRATION_TYPES, p=[0.15, 0.15, 0.35, 0.20, 0.10, 0.05]
        )

    registration = np.array([_registration(c) for c in enterprise])

    # Business vintage (years since establishment), right-skewed toward younger firms.
    vintage = rng.integers(1, 26, size=n).astype(float)
    # skew: square a uniform so more young firms
    vintage = np.floor(rng.random(n) ** 1.6 * 25 + 1).astype(int)

    rows = []
    for i in range(n):
        borrower_id = f"B{i + 1:06d}"
        business_name = (
            f"{rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_NAMES)} "
            f"{rng.choice(_BUSINESS_WORDS)}"
        )
        rows.append({
            "borrower_id": borrower_id,
            "business_name": business_name,
            "business_type": enterprise[i],
            "industry_sector": rng.choice(config.INDUSTRY_SECTORS),
            "state": state_draw[i],
            "district": district_draw[i],
            "business_vintage_years": int(vintage[i]),
            "enterprise_category": enterprise[i],
            "registration_type": registration[i],
        })

    df = pd.DataFrame(rows)
    return df
