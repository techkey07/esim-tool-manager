"""Stripe Style Theme and Design Tokens for eSim Automated Tool Manager.
Concept: "indigo-ink ledger on frosted glass"
Theme: light, crisp 4px geometry, hairline dividers, dense financial-instrument ledger typography.
"""

# Stripe Color Tokens
COLOR_INDIGO_INK = "#533afd"       # Violet action CTA, selected nav, conversion moments
COLOR_INDIGO_HOVER = "#7389ff"     # Violet hover text accent
COLOR_MIDNIGHT_INK = "#061b31"     # Primary heading & body text: deep near-black with cool blue undertone
COLOR_SLATE = "#64748d"            # Gray text accent, tags, links
COLOR_STEEL = "#50617a"            # Tertiary body text, helper copy, table headers
COLOR_SMOKE = "#839bc8"            # Muted violet-tinted text for labels & accents
COLOR_PURE_WHITE = "#ffffff"       # Page canvas, card surfaces
COLOR_MIST = "#f8fafd"             # Header band, subtle section tint
COLOR_FROST = "#e5edf5"            # Primary border color, hairline dividers, hover tint
COLOR_LAVENDER_BORDER = "#b9b9f9"  # Hairline 1px outline button border (ghost CTAs)
COLOR_LILAC_BORDER = "#d6d9fc"     # Secondary outline border, soft rules
COLOR_PERIWINKLE_WASH = "#e8e9ff"  # Lightest violet surface for highlighted cards/pills
COLOR_DEEP_VIOLET = "#182659"      # Heaviest accent stroke

# Ledger Status Signals (Crisp financial indicators)
STATUS_SUCCESS_BG = "#ecfdf5"
STATUS_SUCCESS_TEXT = "#059669"
STATUS_SUCCESS_BORDER = "#a7f3d0"

STATUS_WARNING_BG = "#fffbeb"
STATUS_WARNING_TEXT = "#b45309"
STATUS_WARNING_BORDER = "#fde68a"

STATUS_DANGER_BG = "#fef2f2"
STATUS_DANGER_TEXT = "#dc2626"
STATUS_DANGER_BORDER = "#fecaca"

STATUS_INFO_BG = "#f1f5f9"
STATUS_INFO_TEXT = "#475569"
STATUS_INFO_BORDER = "#cbd5e1"

# Radii Tokens (Stripe Signature 4px squared corners)
RADIUS_BUTTON = 4                  # Small 4px squared buttons
RADIUS_CARD = 4                    # 4px cards with hairline borders
RADIUS_INPUT = 4                   # 4px inputs and dropdowns
RADIUS_NAV = 4                     # 4px navigation tabs
RADIUS_TAG = 9999                  # Hairline capsule for status chips/tags

# Semantic Aliases
COLOR_PRIMARY = COLOR_INDIGO_INK
COLOR_PRIMARY_HOVER = COLOR_INDIGO_HOVER
COLOR_PRIMARY_TEXT = COLOR_PURE_WHITE

COLOR_SECONDARY = COLOR_PURE_WHITE
COLOR_SECONDARY_HOVER = COLOR_MIST
COLOR_SECONDARY_TEXT = COLOR_INDIGO_INK
COLOR_SECONDARY_BORDER = COLOR_LAVENDER_BORDER

COLOR_CANVAS = COLOR_PURE_WHITE
COLOR_SURFACE = COLOR_PURE_WHITE
COLOR_SURFACE_ALT = COLOR_MIST
COLOR_BORDER = COLOR_FROST

COLOR_TEXT_PRIMARY = COLOR_MIDNIGHT_INK
COLOR_TEXT_SECONDARY = COLOR_SLATE
COLOR_TEXT_MUTED = COLOR_STEEL

# Backward Compatibility Aliases for existing views
COLOR_AUBERGINE = COLOR_MIDNIGHT_INK
COLOR_GHOST_LAVENDER = COLOR_PERIWINKLE_WASH
COLOR_PERIWINKLE = COLOR_INDIGO_INK
COLOR_CORNFLOWER_POP = "#2563eb"
COLOR_BUTTERCREAM = STATUS_WARNING_BG
COLOR_BLUSH_MIST = STATUS_DANGER_BG
COLOR_MINT_SIGNAL = STATUS_SUCCESS_TEXT
COLOR_PAPER_WHITE = COLOR_PURE_WHITE
COLOR_OBSIDIAN = COLOR_MIDNIGHT_INK
COLOR_FOG = COLOR_SLATE
COLOR_ASH = COLOR_FROST
COLOR_BONE = COLOR_MIST

# Status Mapping Table
STATUS_COLORS = {
    "Installed": (STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT),
    "Recommended": (STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT),
    "Compatible": (STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT),
    "Verified": (STATUS_SUCCESS_BG, STATUS_SUCCESS_TEXT),
    "Warning": (STATUS_WARNING_BG, STATUS_WARNING_TEXT),
    "Outdated": (STATUS_WARNING_BG, STATUS_WARNING_TEXT),
    "Misconfigured": (STATUS_WARNING_BG, STATUS_WARNING_TEXT),
    "Missing": (STATUS_DANGER_BG, STATUS_DANGER_TEXT),
    "Incompatible": (STATUS_DANGER_BG, STATUS_DANGER_TEXT),
    "Error": (STATUS_DANGER_BG, STATUS_DANGER_TEXT),
    "Configuration Error": (STATUS_DANGER_BG, STATUS_DANGER_TEXT),
    "Unknown": (STATUS_INFO_BG, STATUS_INFO_TEXT),
}


def get_status_color(status: str) -> str:
    """Returns the background hex color for a given status badge."""
    return STATUS_COLORS.get(status, (STATUS_INFO_BG, STATUS_INFO_TEXT))[0]


def get_status_text_color(status: str) -> str:
    """Returns the text hex color for a given status badge."""
    return STATUS_COLORS.get(status, (STATUS_INFO_BG, STATUS_INFO_TEXT))[1]
