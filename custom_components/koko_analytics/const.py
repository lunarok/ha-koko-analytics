"""Constants for the Koko Analytics integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "koko_analytics"

# Koko Analytics 2.x still serves its REST API under the v1 namespace.
API_NAMESPACE: Final = "koko-analytics/v1"
MIN_KOKO_VERSION: Final = "2.0"

CONF_PUBLIC: Final = "public"
CONF_MAX_ITEMS: Final = "max_items"
CONF_SCAN_INTERVAL_MINUTES: Final = "scan_interval_minutes"

DEFAULT_MAX_ITEMS: Final = 10
DEFAULT_SCAN_INTERVAL_MINUTES: Final = 5
MIN_SCAN_INTERVAL_MINUTES: Final = 1
MAX_SCAN_INTERVAL_MINUTES: Final = 60
MAX_ITEMS_LIMIT: Final = 100

# One /stats call over this many days feeds every period sensor
# (today, yesterday, 7 and 30 days with their previous periods, this month).
STATS_HISTORY_DAYS: Final = 60
TOP_LISTS_DAYS: Final = 7
REQUEST_TIMEOUT: Final = timedelta(seconds=20)

ADMIN_DASHBOARD_PATH: Final = "/wp-admin/index.php?page=koko-analytics"
