"""Generate the institution-activity PDF report.

Functions are pure and side-effect-free. The full report pipeline runs ONLY
when invoked as a script (`python -m jc_scripts.core.reports.reporting`), so
importing this module no longer fires Mongo aggregations or wkhtmltopdf.
"""

import math
import os
from datetime import datetime, timedelta

import pdfkit
from jinja2 import Environment, FileSystemLoader

from jc_scripts.core.db import get_jc_collection
from jc_scripts.core.platform_paths import detect_wkhtmltopdf, reports_dir


def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


def students_logged_in_daily(login_history, days=30):
    cutoff = datetime.utcnow() - timedelta(days=days)
    pipeline = [
        {"$match": {"login_time": {"$gte": cutoff}}},
        {"$project": {"user_id": 1, "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$login_time"}}}},
        {"$group": {"_id": {"user": "$user_id"}, "days": {"$addToSet": "$date"}}},
        {"$project": {"user_id": "$_id.user", "day_count": {"$size": "$days"}}},
        {"$match": {"day_count": {"$gte": days}}},
    ]
    return list(login_history.aggregate(pipeline))


def far_login_locations(login_history, central_lat=18.6309, central_lon=73.7378,
                        threshold_km=50, days=30):
    cutoff = datetime.utcnow() - timedelta(days=days)
    pipeline = [
        {"$match": {"login_time": {"$gte": cutoff}}},
        {"$group": {"_id": {"lat": "$latitude", "lon": "$longitude"}}},
    ]
    unique_locations = list(login_history.aggregate(pipeline))
    out = []
    for loc in unique_locations:
        lat = loc["_id"].get("lat")
        lon = loc["_id"].get("lon")
        if lat is None or lon is None:
            continue
        distance = haversine(central_lat, central_lon, lat, lon)
        if distance > threshold_km:
            out.append({"lat": lat, "lon": lon, "distance_km": round(distance, 2)})
    return out


def alerts_by_timeframe(jc_alerts):
    now = datetime.utcnow()
    timeframes = {
        "today":    now - timedelta(days=1),
        "1_week":   now - timedelta(weeks=1),
        "2_weeks":  now - timedelta(weeks=2),
        "3_months": now - timedelta(days=90),
        "6_months": now - timedelta(days=180),
    }
    return {label: jc_alerts.count_documents({"createdAt": {"$gte": start}})
            for label, start in timeframes.items()}


def profiles_grouped_by_company(jc_profiles):
    pipeline = [
        {"$match": {"resume_found": True}},
        {"$lookup": {"from": "companies", "localField": "company",
                     "foreignField": "_id", "as": "company_info"}},
        {"$unwind": "$company_info"},
        {"$group": {"_id": "$company_info.company_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    return list(jc_profiles.aggregate(pipeline))


def render_report(output_pdf="report_template1.pdf",
                  output_html="report_template1.html"):
    jc_alerts = get_jc_collection('jobsconfirmed', 'jobalerts')
    login_history = get_jc_collection('jobsconfirmed', 'loginhistories')
    jc_profiles = get_jc_collection('jobsconfirmed', 'profiles')

    students_daily = students_logged_in_daily(login_history)
    far_locations = far_login_locations(login_history)
    alerts_count = alerts_by_timeframe(jc_alerts)
    profiles_resume = profiles_grouped_by_company(jc_profiles)

    template_dir = reports_dir()
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template("report_template.html")

    html_out = template.render(
        generated_on=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        students_daily=students_daily,
        far_locations=far_locations,
        alerts_count=alerts_count,
        profiles_resume=profiles_resume,
    )

    html_path = os.path.join(template_dir, output_html)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_out)

    wkhtmltopdf_path = detect_wkhtmltopdf()
    if not wkhtmltopdf_path:
        raise RuntimeError("wkhtmltopdf not found. Install it or set JC_WKHTMLTOPDF_BINARY.")

    config = pdfkit.configuration(wkhtmltopdf=wkhtmltopdf_path)
    pdf_path = os.path.join(template_dir, output_pdf)
    pdfkit.from_file(html_path, pdf_path, configuration=config)
    return {"html": html_path, "pdf": pdf_path}


if __name__ == "__main__":
    paths = render_report()
    print(f"HTML: {paths['html']}")
    print(f"PDF : {paths['pdf']}")
