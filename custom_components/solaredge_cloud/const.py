"""Constants for SolarEdge Cloud (Monitoring API V2)."""

from datetime import time, timedelta
import logging

DOMAIN = "solaredge_cloud"
LOGGER = logging.getLogger(__package__)

API_BASE_URL = "https://monitoringapi.solaredge.com/v2"
OAUTH2_AUTHORIZE = "https://connect.solaredge.com/authorize"
OAUTH2_TOKEN = f"{API_BASE_URL}/oauth2/token"
OAUTH2_SCOPE = "SITE_DATA DEVICE_DATA"
CALLBACK_PATH = "/api/solaredge_cloud/callback"
DEVELOPER_PORTAL_URL = "https://developer.solaredge.com/"

CONF_SITE_ID = "site_id"
CONF_CLIENT_ID = "client_id"
CONF_CLIENT_SECRET = "client_secret"
CONF_TOKEN = "token"

# The free tier gives ~2000 credits per month (≈ 65 per day) and 10 per minute;
# every call costs one credit, except the credit balance (free). The coordinator
# ticks every 5 minutes but only calls an endpoint when its interval has passed:
# ~56 paid calls per day.
TICK_INTERVAL = timedelta(minutes=5)
DAY_INTERVAL_SUN_UP = timedelta(minutes=30)
DAY_INTERVAL_SUN_DOWN = timedelta(hours=3)
# One extra daily read just before midnight: consumption and grid import keep
# counting at night, and the night interval would miss the last hours of the day.
DAY_FINAL_READ = time(23, 50)
MONTH_INTERVAL = timedelta(hours=3)
YEAR_INTERVAL = timedelta(hours=6)
LIFETIME_INTERVAL = timedelta(hours=6)
DETAILS_INTERVAL = timedelta(hours=24)
ALERTS_INTERVAL = timedelta(hours=3)
BENEFITS_INTERVAL = timedelta(hours=24)
DEVICES_INTERVAL = timedelta(hours=24)
# Free of charge: this call costs 0 credits.
CREDITS_INTERVAL = timedelta(hours=1)
ERROR_BACKOFF = timedelta(minutes=30)
