"""
Verified, zero-key RSS sources spanning Indian Equities, Corporate Actions,
RBI Monetary Policy, SEBI Regulations, and Government Policy (PIB).
"""

RSS_SOURCES = [
    {
        "name": "Economic Times Stocks",
        "url": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
        "default_category": "Corporate & Earnings",
        "reliability": "Tier-1 Financial Media",
        "weight": 1.0,
    },
    {
        "name": "Economic Times Markets",
        "url": "https://economictimes.indiatimes.com/rssfeedsdefault.cms",
        "default_category": "Sector & Commodity",
        "reliability": "Tier-1 Financial Media",
        "weight": 0.9,
    },
    {
        "name": "Livemint Markets",
        "url": "https://www.livemint.com/rss/markets",
        "default_category": "Sector & Commodity",
        "reliability": "Tier-1 Financial Media",
        "weight": 1.0,
    },
    {
        "name": "Livemint Companies",
        "url": "https://www.livemint.com/rss/companies",
        "default_category": "Corporate & Earnings",
        "reliability": "Tier-1 Financial Media",
        "weight": 1.0,
    },
    {
        "name": "Livemint Industry",
        "url": "https://www.livemint.com/rss/industry",
        "default_category": "Sector & Commodity",
        "reliability": "Tier-1 Financial Media",
        "weight": 0.95,
    },
    {
        "name": "Business Standard",
        "url": "https://www.business-standard.com/rss/home_page_top_stories.rss",
        "default_category": "Global Macro",
        "reliability": "Tier-1 Financial Media",
        "weight": 0.95,
    },
    {
        "name": "RBI Press Releases",
        "url": "https://rbi.org.in/pressreleases_rss.xml",
        "default_category": "RBI / Monetary",
        "reliability": "Official Regulator",
        "weight": 1.2,
    },
    {
        "name": "SEBI Press & Circulars",
        "url": "https://www.sebi.gov.in/sebirss.xml",
        "default_category": "SEBI / Regulatory",
        "reliability": "Official Regulator",
        "weight": 1.2,
    },
    {
        "name": "PIB India Policy",
        "url": "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1",
        "default_category": "Government Policy",
        "reliability": "Official Government",
        "weight": 1.15,
    },
]

NOISE_PATTERNS = [
    "horoscope", "cricket", "ipl ", "bollywood", "weather forecast",
    "bank holiday", "gold rate today in", "silver rate today in",
    "petrol price today in", "diesel price today in", "stocks to buy under",
    "multibagger", "penny stock", "astrology", "celebrity", "wedding",
    "recipe", "quiz:", "crossword", "school holiday", "scheme for writing books",
    "tender invited for housekeeping", "recruitment", "interview result",
]

CATALYST_SIGNALS = [
    "q1", "q2", "q3", "q4", "results", "profit", "revenue", "ebitda", "margin",
    "order", "contract", "deal", "acquisition", "merger", "demerger", "buyback",
    "qip", "ipo", "block deal", "stake", "f&o", "nifty", "sensex", "sebi", "rbi",
    "repo", "inflation", "gdp", "gst", "tariff", "duty", "pli", "cabinet",
    "usfda", "approval", "ban", "penalty", "cyberattack", "resigns", "cfo", "ceo",
    "crude", "brent", "opec", "fed", "rupee", "yield", "capex", "tender",
    "upgrade", "downgrade", "dividend", "bonus", "split", "guidance", "outlook",
]
