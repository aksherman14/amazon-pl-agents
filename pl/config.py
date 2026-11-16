"""All go/no-go thresholds in one place. Tune here, not in code."""

# --- Market (Amazon) gates ---
PRICE_MIN = 20.0            # sell price range, USD
PRICE_MAX = 60.0
TOP_SELLER_MAX_REVIEWS = 500  # at least 3 of top 10 must be under this
MIN_EASY_COMPETITORS = 3
MIN_NICHE_MONTHLY_UNITS = 3000   # top-10 combined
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
