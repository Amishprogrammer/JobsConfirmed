import os

# Scraper LinkedIn account credentials. Prefer environment variables so secrets
# are not committed to source control. The literals are legacy fallbacks and
# should be removed once the deployment sets LINKEDIN_MAIL / LINKEDIN_PASSWORD
# (and the committed password rotated).
LINKEDIN_MAIL = os.environ.get("LINKEDIN_MAIL", "amishsingh121012@gmail.com")
LINKEDIN_PASSWORD = os.environ.get("LINKEDIN_PASSWORD", "Unpxvat@12")
