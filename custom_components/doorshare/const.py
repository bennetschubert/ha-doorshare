"""Constants for the DoorShare integration."""

DOMAIN = "doorshare"
SUBENTRY_TYPE_LINK = "link"

STORAGE_KEY = f"{DOMAIN}.links"
STORAGE_VERSION = 1

CONF_DOORS = "doors"
CONF_BASE_URL = "base_url"
CONF_ALLOW_NON_ADMIN = "allow_non_admin"
CONF_NON_ADMIN_DOORS = "non_admin_doors"

CARD_JS_URL = "/doorshare/doorshare-card.js"

ALLOWED_DOOR_DOMAINS = ("lock", "button", "cover", "script", "switch")
DURATION_OPTIONS = ("15m", "1h", "today", "weekend", "permanent", "custom")

COOKIE_NAME = "doorshare_device"
COOKIE_MAX_AGE_SECONDS = 365 * 24 * 60 * 60  # 1 year (sliding)

MAX_PIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
OPEN_COOLDOWN_SECONDS = 3
MAX_API_BODY_BYTES = 4096
EXPIRED_RETENTION_DAYS = 7
MAX_TRUSTED_DEVICES = 10
MAX_TRACKED_IPS = 1000

GUEST_PAGE_PATH = "/doorshare"
GUEST_PREVIEW_PATH = "/doorshare/preview.png"
GUEST_API_PATH = "/api/doorshare"

EVENT_DOOR_OPENED = f"{DOMAIN}_door_opened"
EVENT_PIN_LOCKED_OUT = f"{DOMAIN}_pin_locked_out"
EVENT_ACCESS_DENIED = f"{DOMAIN}_access_denied"
