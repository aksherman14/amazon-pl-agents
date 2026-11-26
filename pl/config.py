"""All go/no-go thresholds in one place. Tune here, not in code."""

# --- Market (Amazon) gates ---
PRICE_MIN = 20.0            # sell price range, USD
PRICE_MAX = 60.0
TOP_SELLER_MAX_REVIEWS = 500  # at least 3 of top 10 must be under this
MIN_EASY_COMPETITORS = 3
MIN_NICHE_MONTHLY_UNITS = 0      # retired 2026-11-15 — replaced by per-listing tiers below
MAX_BRAND_SHARE = 0.40           # one brand's share of top-10 units
AMAZON_SELLS = False             # reject if Amazon itself sells

# --- Stability gates (Keepa history) ---
MAX_PRICE_CHANGE_30D = 0.20      # >20% move within any 30 days = flag
MAX_CURRENT_VS_MEDIAN = 0.15     # current price vs 365d median
MAX_BSR_SPIKE_RATIO = 3.0        # short spike: min BSR 30d vs median 90d
MAX_SELLER_GROWTH_90D = 0.50     # seller/listing count growth = price war coming
MAX_SEASONALITY_RATIO = 2.0      # best month units / worst month units

# --- Profit gates ---
DEFAULT_DUTY = 0.40              # China: Sec.301 + 12.5% forced-labor 301 + MFN (conservative)
DUTY_BY_COUNTRY = {'CN': 0.40, 'IN': 0.20, 'VN': 0.20, 'PK': 0.20, 'TR': 0.20}  # non-China = assumed, verify HTS
REFERRAL_FEE = 0.15              # most categories; override per product
TACOS = 0.08                     # steady-state ad spend (% of revenue) used for the margin gate
LAUNCH_TACOS = 0.15              # first ~3 months; shown as launch cost, not in margin
LAUNCH_MONTHS = 3
RETURNS_RESERVE = 0.03
MIN_NET_MARGIN = 0.30
MIN_ROI = 0.80                   # net profit / landed cost

# --- First order ---
FIRST_ORDER_DAYS = 60
LAUNCH_BUFFER = 0.15             # giveaways, vine, damage
FIRST_ORDER_MIN = 300
FIRST_ORDER_MAX = 1000

# --- Sourcing gates ---
MIN_MANUFACTURERS = 2            # alternatives required to move forward
MIN_SUPPLIER_YEARS = 3
TRADER_NAME_WORDS = ("trading", "import", "export", "supply chain", "commerce", "international trade")

# --- Size pre-screen ---
MAX_BILLABLE_LB = 2.0
MAX_FBA_FEE_SHARE = 0.20       # FBA fee / sell price

# Brand families: products that can launch under one shared brand (Ali's call, 2026-11-15).
BRAND_FAMILIES = {
    "orthopedic-support": {
        "label": "Orthopedic support brand",
        "keywords": ("brace", "hernia", "truss", "posture", "sacroiliac", "si joint", "lumbar",
                     "splint", "hip & waist supports", "back support", "knee support", "wrist support"),
        "pitch": "One brand for braces & belts: shared reviews, cross-sell, bundles, one factory cluster (Hebei).",
    },
}

# --- Definitions (Ali, 2026-11-15) ---
# Niche = the same product form (same use + design class). Niche units/month = sum over UNIQUE parent
# listings (variations counted once via parent_asin) for the last 30 days. Amazon "bought in past month"
# badges and Keepa sales estimates are ESTIMATES. Brand share = one brand's units / niche units, same window.

# --- Extra per-unit costs (estimates until Seller Central gives real numbers) ---
INBOUND_PLACEMENT = 0.30         # $/unit, Amazon inbound placement fee (minimal-split option, std size)
STORAGE_PER_CUFT_MONTH = 1.20    # $/cu ft/month blended (0.78 Jan–Sep, 2.40 Oct–Dec)
DEFAULT_CUFT = 0.05              # used if package size unknown (marked estimated)
INSPECTION_COST = 300.0          # pre-shipment inspection, added to cash
SAMPLES_COST = 150.0

# --- New-seller opportunity ---
NEWCOMER_MONTHS = 18             # a listing launched within this many months is a "newcomer"
NEWCOMER_MIN_UNITS = 300         # newcomer counts as winning if it sells this much per month
MIN_WINNING_NEWCOMERS = 2        # need this many winning newcomers for "demand reaches new brands"

# --- Stress test (information + Watch trigger) ---
STRESS_PRICE_DROP = 0.15
STRESS_COST_RISE = 0.20
STRESS_SALES_FACTOR = 0.5        # sells at half the planned speed
STRESS_MIN_MARGIN_SINGLE = 0.12  # if any single scenario falls below this → Watch

# --- Final verdict labels ---
V_REQUEST, V_WATCH, V_REJECT = "REQUEST SAMPLES", "WATCH", "REJECT"

# ===================== Wholesale / brand resale track (Ali, 2026-11-15) =====================
# Buy an existing brand from the brand or its US distributor and resell on the existing listing.
WS_MIN_FBA_SELLERS = 3          # 3+ resellers sharing the listing = brand lets people resell
WS_MAX_FBA_SELLERS = 15         # more = Buy Box split too thin
WS_MIN_UNITS_PER_SELLER = 30    # listing units / sellers, per month
WS_MIN_MONTHLY_UNITS = 300      # listing units/month
WS_MAX_AMAZON_BUYBOX = 0.30     # Amazon holding the Buy Box more than this = skip
WS_MAX_PRICE_SWING = 0.15       # 90-day price swing
WS_MIN_MARGIN = 0.15            # wholesale margins are thinner than private label
WS_MIN_ROI = 0.30
WS_PREP_INBOUND = 0.50          # $/unit prep + inbound placement
WS_FREIGHT_US = 0.40            # $/unit distributor → FBA (US ground), estimate
WS_RETURNS = 0.03
# Food allowed for wholesale (Ali, 2026-11-15) — drinks excluded (heavy), clothing excluded.
WS_EXCLUDE_CATEGORIES = ("beverage", "drink", "water", "juice", "soda", "coffee drinks", "clothing", "apparel",
                         "wine", "beer", "spirits", "alcohol")
WS_FOOD_WORDS = ("grocery", "gourmet", "food", "snack", "candy", "spice", "seasoning", "pantry", "baking", "honey",
                 "nuts", "dried fruit", "sauce", "condiment", "tea", "coffee beans")
WS_HARAM_WORDS = ("pork", "bacon", "ham", "lard", "gelatin", "wine", "rum", "liqueur", "beer", "alcohol", "vanilla extract")
WS_FOOD_MIN_SHELF_DAYS = 90     # FBA needs ≥90 days of shelf life at arrival
V_CONTACT = "CONTACT SUPPLIER"


# ===================== Demand tiers (Ali spec, 2026-11-15 — replaces the 3,000/mo niche rule) =====================
# Per COMPETING LISTING (parent counted once), estimated units over the last 30 days.
MAIN_MIN_UNITS = 1000            # main list
WATCH_MIN_UNITS = 500            # secondary watchlist 500–999, only with attractive margin/competition/differentiation
MIN_BRANDS_AT_THRESHOLD = 2      # independent brands sustaining the tier (one bestseller alone ≠ proven)
WATCH_TIER_MIN_MARGIN = 0.35     # secondary tier needs a better margin than the main list
TOP_RANK_PRIORITY = 10000        # main-category rank considered "top"; sales estimate decides, rank only prioritises
RANK_SEGMENTS = [(1, 100), (101, 500), (501, 1000), (1001, 2500), (2501, 5000), (5001, 10000)]
# Our own sales scenarios (ASSUMPTIONS, not forecasts): share of the median qualifying competitor's daily units
OUR_SALES_SCENARIOS = {"low": 0.25, "base": 0.5, "high": 1.0}
PRODUCTION_DAYS = 30             # default when no quote
SHIPPING_DAYS = 40               # sea freight door-to-FBA incl. check-in
REORDER_SAFETY_DAYS = 14

# --- Stage-A bulk screen (cheap, per finder row) ---
PL_EXCLUDE_WORDS = ("grocery", "gourmet food", "beverage", "drink", "clothing", "shoes", "jewelry", "apparel",
                    "wine", "beer", "whiskey", "liquor", "cocktail", "bar tools", "vape", "cigar", "hookah")
BIG_BRANDS = ("3m", "amazon basics", "amazonbasics", "mueller", "copper fit", "dr. scholl's", "futuro", "ace",
              "oxo", "rubbermaid", "cuisinart", "kitchenaid", "anker", "apple", "samsung", "philips", "braun",
              "nike", "adidas", "under armour", "lego", "hasbro", "mattel", "loreal", "l'oreal", "neutrogena",
              "cerave", "olay", "dove", "gillette", "colgate", "crest", "oral-b", "purina", "kong", "black+decker",
              "dewalt", "milwaukee", "stanley", "bosch", "makita", "ryobi", "craftsman", "scotch", "post-it",
              "sharpie", "bic", "crayola", "elmer's", "hp", "logitech", "sony", "lg", "ninja", "keurig", "yeti",
              "stanley 1913", "hydro flask", "contigo", "zojirushi", "vitamix", "dyson", "shark", "bissell")
MAX_SCREEN_WEIGHT_G = 900       # ~2 lb billable ceiling, pre-screen

# Existing-brand (wholesale) leads are sent to the TELEGRAM_EX_BRANDS chat only once the
# Amazon seller account is live again (Ali, 2026-11-16). Flip to True when it is.
SELLER_ACCOUNT_ACTIVE = True  # Ali 2026-11-25: new seller account live

# Ali 2026-11-21: nothing over 2 lb — sourcing/shipping too expensive. Hard rule, also for near misses.
MAX_PRODUCT_WEIGHT_G = 907
