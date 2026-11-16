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
