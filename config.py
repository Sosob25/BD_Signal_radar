import os

# OpenCode settings
OPENCODE_BIN = os.getenv("OPENCODE_BIN", "opencode")
MODEL = os.getenv("OPENCODE_MODEL", "opencode/big-pickle")

# Runtime settings
MAX_ARTICLES_PER_ACCOUNT = 4
NEWS_TIMEOUT_SECONDS = 20
LLM_TIMEOUT_SECONDS = 240

# The accounts the agent will monitor.
# Replace these with your own target accounts when running a pilot.
WATCHLIST = {
    "Stripe": {
        "industry": "Fintech",
        "employees": 8000,
        "region": "Global",
        "profile": (
            "Payments and financial infrastructure company. Large engineering "
            "organization with high AI maturity and a modern data stack."
        ),
    },
    "Notion": {
        "industry": "Software/SaaS",
        "employees": 800,
        "region": "US",
        "profile": (
            "Productivity and collaboration software company moving upmarket. "
            "Growing enterprise sales motion and expanding AI features."
        ),
    },
    "Freshworks": {
        "industry": "Software/SaaS",
        "employees": 5000,
        "region": "Global",
        "profile": (
            "Customer support and IT service management software company. "
            "Expanding AI products and competing in the enterprise segment."
        ),
    },
    "Razorpay": {
        "industry": "Fintech",
        "employees": 3000,
        "region": "India",
        "profile": (
            "Indian payments and business banking platform. Strong developer "
            "ecosystem and growing enterprise customer base."
        ),
    },
    "Zoho": {
        "industry": "Software/SaaS",
        "employees": 15000,
        "region": "Global",
        "profile": (
            "Business software suite with a broad product portfolio. Large "
            "SMB base and expanding AI and enterprise offerings."
        ),
    },
}

# Signal categories the model must choose from.
SIGNAL_TYPES = [
    "funding",
    "hiring",
    "leadership",
    "product",
    "expansion",
    "noise",
]

# Simple ICP rules used later by the scoring module.
HIGH_FIT_INDUSTRY_KEYWORDS = [
    "software",
    "saas",
    "ai",
    "cloud",
    "fintech",
]

MODERN_STACK_KEYWORDS = [
    "salesforce",
    "hubspot",
    "snowflake",
    "segment",
]
