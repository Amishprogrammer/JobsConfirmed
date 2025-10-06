import os
from jc_scripts.core.db import get_jc_collection
from datetime import datetime, timedelta
import math
from jinja2 import Environment, FileSystemLoader
import pdfkit   # or use WeasyPrint

jc_alerts = get_jc_collection('jobsconfirmed', 'jobalerts')
login_history = get_jc_collection('jobsconfirmed', 'loginhistories')
jc_profiles = get_jc_collection('jobsconfirmed', 'profiles')

# --- Helper: Haversine Distance ---
def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2) ** 2 +
         math.cos(math.radians(lat1)) *
         math.cos(math.radians(lat2)) *
         math.sin(dlon/2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))

# --- 1. Students who logged in daily in last 30 days ---
cutoff = datetime.utcnow() - timedelta(days=30)

pipeline_logins = [
    {"$match": {"login_time": {"$gte": cutoff}}},
    {"$project": {"user_id": 1, "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$login_time"}}}},
    {"$group": {"_id": {"user": "$user_id"}, "days": {"$addToSet": "$date"}}},
    {"$project": {"user_id": "$_id.user", "day_count": {"$size": "$days"}}},
    {"$match": {"day_count": {"$gte": 30}}}
]
students_daily = list(login_history.aggregate(pipeline_logins))

# --- 2. Unique login locations ---
central_lat, central_lon = 18.6309, 73.7378
pipeline_locations = [
    {"$match": {"login_time": {"$gte": cutoff}}},
    {"$group": {"_id": {"lat": "$latitude", "lon": "$longitude"}}}
]
unique_locations = list(login_history.aggregate(pipeline_locations))
far_locations = []
for loc in unique_locations:
    lat, lon = loc["_id"]["lat"], loc["_id"]["lon"]
    if lat is not None and lon is not None:
        distance = haversine(central_lat, central_lon, lat, lon)
        if distance > 50:
            far_locations.append({"lat": lat, "lon": lon, "distance_km": round(distance, 2)})

# --- 3. Alerts counts ---
now = datetime.utcnow()
timeframes = {
    "today": now - timedelta(days=1),
    "1_week": now - timedelta(weeks=1),
    "2_weeks": now - timedelta(weeks=2),
    "3_months": now - timedelta(days=90),
    "6_months": now - timedelta(days=180),
}
alerts_count = {label: jc_alerts.count_documents({"createdAt": {"$gte": start_time}})
                for label, start_time in timeframes.items()}

# --- 4. Profiles grouped by company_name ---
pipeline_profiles = [
    {"$match": {"resume_found": True}},
    {"$lookup": {
        "from": "companies",
        "localField": "company",
        "foreignField": "_id",
        "as": "company_info"
    }},
    {"$unwind": "$company_info"},
    {"$group": {"_id": "$company_info.company_name", "count": {"$sum": 1}}},
    {"$sort": {"count": -1}}
]
profiles_resume = list(jc_profiles.aggregate(pipeline_profiles))

# --- Render HTML using Jinja2 ---

template_dir = r"C:\\Users\\KIIT\\Documents\\Amish_ProgrammerGitHub\\jobsconfirmed\\jc_scripts\\core\\reports"
env = Environment(loader=FileSystemLoader(template_dir))
template = env.get_template("report_template.html")
template = env.get_template("report_template.html")

html_out = template.render(
    generated_on=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
    students_daily=students_daily,
    far_locations=far_locations,
    alerts_count=alerts_count,
    profiles_resume=profiles_resume
)

# Save HTML for debugging
with open("report_template1.html", "w", encoding="utf-8") as f:
    f.write(html_out)

# --- Generate PDF ---
path_wkhtmltopdf = r"C:\\Program Files\\wkhtmltopdf\\bin\\wkhtmltopdf.exe"
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

pdfkit.from_file("report_template1.html", "report_template1.pdf", configuration=config)  # Requires wkhtmltopdf installed
# Alternatively:
# from weasyprint import HTML
# HTML(string=html_out).write_pdf("report.pdf")
