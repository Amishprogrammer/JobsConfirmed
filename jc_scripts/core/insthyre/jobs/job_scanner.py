import time
import random
from jc_scripts.core.logger import log
from jc_scripts.core.db import get_jc_collection, safe_insert
from jc_scripts.core.insthyre.helpers.request_helpers import (
    get_session_with_retries, get_random_user_agent, session_get_response)
jc_keywords = get_jc_collection('jobsconfirmed', 'keywords')
jc_jobs =  get_jc_collection('jobsconfirmed', 'jobs')
jc_jobs_alerts = get_jc_collection('jobsconfirmed', 'jobalerts')

instahyre_headers = {
    "priority": "u=1, i",
    "referer": "https://www.instahyre.com/search-jobs",
    "sec-fetch-site": "same-origin",
    "sec-gpc": "1",
    "user-agent": get_random_user_agent()
}
instahyre_headers['Accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
instahyre_headers['Accept-Language'] = 'en-US,en;q=0.5'
instahyre_headers['Accept-Encoding'] = 'gzip, deflate, br'

experience_levels= {
        "0": [0],
        "1": [1,2],
        "2": list(range(3,7)),
        "3": list(range(7,13)),
        "4": list(range(13,21)),
        "5": list(range(21,31)),
        "6": list(range(31,40))
    }

def get_experience_key(value: int) -> str | None:
    """
    Return the key of the experience_levels dict
    into which the given value falls.
    If not found, return None.
    """
    for key, years in experience_levels.items():
        if value in years:
            return key
    return None

def generate_full_cookie(session, ga4_property="0PQL61K7YN", ua_property="UA-45611607-3"):
    now = int(time.time())
    csrftoken = session.cookies.get("csrftoken", "")
    gid_client_id = random.randint(1000000000, 9999999999)
    gid = f"_gid=GA1.2.{gid_client_id}.{now}"
    ga_client_id = random.randint(100000000, 999999999)
    ga = f"_ga=GA1.2.{ga_client_id}.{now}"
    session_length = random.randint(300, 1800)
    event_count = random.randint(1, 100)
    ga4 = f"_ga_{ga4_property}=GS2.1.s{now}$o1$g1$t{now + session_length}$j{event_count}$l0$h0"
    gat = f"_gat_{ua_property}=1"
    cookie_string = f"csrftoken={csrftoken}; {gid}; {ga4}; {ga}; {gat}"
    return cookie_string

def _detect_block(response, raw):
    """
    Best-effort block / rate-limit detection on the response.

    `response` is the parsed JSON (dict) when json_response=True; `raw` is the
    raw text/bytes if available. Returns a string status or None.
    """
    if not response and not raw:
        return "empty_response"
    blob = ""
    if isinstance(response, dict):
        blob = (response.get("detail", "") or response.get("error", "") or "").lower()
    if raw:
        try:
            blob += " " + (raw[:2000].decode("utf-8", errors="ignore")
                           if isinstance(raw, (bytes, bytearray)) else str(raw)[:2000])
        except Exception:
            pass
    blob = blob.lower()
    for marker in ("captcha", "cloudflare", "access denied", "blocked",
                   "rate limit", "too many requests", "forbidden"):
        if marker in blob:
            return f"blocked:{marker}"
    return None


def scrape_one_year(session, year_bucket, max_pages, base_url="https://www.instahyre.com",
                    keyword=None):
    """
    Scrape a single experience-year bucket OR a single keyword query.

    - year mode  (default): pass `year_bucket=N` (0..39), no `keyword`.
    - keyword mode: pass `year_bucket=None` + `keyword="python developer"`.

    In keyword mode the `years=` URL filter is omitted (Instahyre returns
    matches across all experience levels) and an extra jobalert is inserted
    against the search keyword itself — that way the product's "python" /
    "python developer" alert feeds pick up new hits even if the job's own
    keyword tags don't include the exact phrase.

    Aborts and returns on first sign of block (HTTP 4xx via session helper,
    or block markers in response body).
    """
    from urllib.parse import quote_plus
    stats = {"pages": 0, "new_jobs": 0, "new_alerts": 0,
             "early_exit": None, "blocked": False}
    params = ["company_size=0", "isLandingPage=true", "offset=0", "job_type=0"]
    if year_bucket is not None:
        params.append(f"years={year_bucket}")
    if keyword:
        params.append(f"q={quote_plus(keyword)}")
    search_url = (f"https://www.instahyre.com/api/v1/job_search?"
                  + "&".join(params))
    next_link = 'hehe'
    meta_data = {}

    while next_link and stats["pages"] < max_pages:
        instahyre_headers['user-agent'] = get_random_user_agent()
        instahyre_headers['referer'] = meta_data.get('previous',
                                                     'https://www.instahyre.com/search-jobs')
        response, _ctype = session_get_response(
            'instahyre', session, search_url, log,
            headers=instahyre_headers, tout=30,
            json_response=True, rate=1.18)

        instahyre_headers['Cookie'] = generate_full_cookie(session)
        instahyre_headers["x-csrftoken"] = session.cookies.get("csrftoken")

        blocked = _detect_block(response, None)
        if blocked:
            log.error(f"[insthyre] Block signal detected: {blocked}. Aborting year={year_bucket}.")
            stats["blocked"] = True
            stats["early_exit"] = blocked
            break

        if not isinstance(response, dict):
            log.warning(f"[insthyre] non-dict response for year={year_bucket}; abort")
            stats["early_exit"] = "non_dict_response"
            break

        meta_data = response.get('meta', {}) or {}
        job_lists = response.get('objects', []) or []
        stats["pages"] += 1

        dup_streak = 20  # count down per page; 0 means "all on this page already in DB"
        for job_details in job_lists:
            job_doc = {
                'job_title': job_details.get('title'),
                'job_link': job_details.get('public_url'),
                'location': job_details.get('locations'),
                'source': 'Instahyre',
                'company': job_details.get('employer', {}).get('company_name', '').lower(),
            }
            job_id = safe_insert(jc_jobs, {'job_link': job_doc['job_link']}, job_doc)
            if not job_id:
                dup_streak -= 1
                existing = jc_jobs.find_one({'job_link': job_doc['job_link']})
                if not existing:
                    log.error(f"Insthyre job vanished post-insert: {job_doc.get('job_link')}")
                    continue
                job_id = existing.get('_id')
            else:
                stats["new_jobs"] += 1

            # Build the keyword pool: job's own tags PLUS the search query
            # (so a "python" search produces a "python" jobalert even if the
            # job's tags don't already include that exact token).
            all_kws = list(job_details.get('keywords', []) or [])
            if keyword:
                all_kws.append(keyword)
            # Per-job experience bucket: in year-mode use the explicit bucket;
            # in keyword-mode we don't know per-job seniority from the listing
            # response, so default to 0 (Instahyre's "0-2 yrs" tier).
            exp_for_alert = (int(get_experience_key(year_bucket) or 0)
                             if year_bucket is not None else 0)
            seen_kw_ids = set()
            for key in all_kws:
                kw_lower = (key or "").lower().strip()
                if not kw_lower:
                    continue
                keyword_doc = jc_keywords.find_one({'keyword': kw_lower})
                kid = keyword_doc.get('_id') if keyword_doc else safe_insert(
                    jc_keywords, {'keyword': kw_lower}, {'keyword': kw_lower})
                if not kid:
                    continue
                if kid in seen_kw_ids:
                    continue
                seen_kw_ids.add(kid)
                alert = {'keyword': kid, 'job': job_id,
                         'experience': exp_for_alert}
                if safe_insert(jc_jobs_alerts, alert, alert):
                    stats["new_alerts"] += 1

        if dup_streak == 0:
            log.info(f"[insthyre] year={year_bucket} fully covered (all 20 dup on page); break")
            stats["early_exit"] = "all_dup"
            break

        next_link = (meta_data or {}).get('next')
        if not next_link:
            stats["early_exit"] = "no_next_link"
            break
        search_url = base_url + next_link

    if stats["pages"] >= max_pages and not stats["early_exit"]:
        stats["early_exit"] = "max_pages_cap"

    return stats


def collect_job_links_to_db(year_start=0, year_end=39, max_pages_per_year=5,
                            inter_year_sleep_range=(0, 0)):
    """
    Scrape a range of year buckets [year_start..year_end] inclusive, capped at
    `max_pages_per_year` per year and with optional jittered inter-year sleep
    (default 0 — assume cron schedules separate fires).

    Aborts immediately on block detection in any year.
    """
    overall = {"years_scraped": 0, "new_jobs": 0, "new_alerts": 0,
               "blocked": False, "block_year": None}
    session = get_session_with_retries()
    for year_bucket in range(year_start, year_end + 1):
        if overall["years_scraped"] > 0 and inter_year_sleep_range[1] > 0:
            wait_s = random.randint(*inter_year_sleep_range)
            log.info(f"[insthyre] inter-year sleep {wait_s}s")
            time.sleep(wait_s)

        log.info(f"[insthyre] === scraping year_bucket={year_bucket} "
                 f"(max_pages={max_pages_per_year}) ===")
        s = scrape_one_year(session, year_bucket, max_pages_per_year)
        overall["years_scraped"] += 1
        overall["new_jobs"] += s["new_jobs"]
        overall["new_alerts"] += s["new_alerts"]

        log.info(f"[insthyre] year={year_bucket} done: pages={s['pages']} "
                 f"new_jobs={s['new_jobs']} new_alerts={s['new_alerts']} "
                 f"exit={s['early_exit']}")

        if s["blocked"]:
            overall["blocked"] = True
            overall["block_year"] = year_bucket
            log.error(f"[insthyre] ABORT — block detected at year={year_bucket}; "
                      "leaving remaining years for next cron fire.")
            break

    try:
        session.close()
    except Exception:
        pass

    log.info(f"[insthyre] === RUN COMPLETE: {overall} ===")
    return overall


def _parser():
    import argparse
    p = argparse.ArgumentParser(description="Instahyre job scraper (rate-limited)")
    p.add_argument("--years", default="0-39",
                   help="Year bucket range, inclusive (e.g. '0-5' or '7-12'). "
                        "Default '0-39' covers everything. Ignored when "
                        "--keyword is set.")
    p.add_argument("--max-pages-per-year", type=int, default=5,
                   help="Hard cap on pages fetched per year (default 5)")
    p.add_argument("--inter-year-sleep", type=int, default=0,
                   help="Max seconds to sleep between year buckets. "
                        "Default 0 — cron handles spacing; safer.")
    # Keyword mode (orthogonal to year buckets — daily keyword crons fire
    # alongside the weekly year-bucket sweep).
    p.add_argument("--keyword", default=None,
                   help="If set, search Instahyre by this query string instead "
                        "of year buckets (e.g. 'python developer'). Adds a "
                        "jobalert against this keyword for every new hit.")
    p.add_argument("--max-pages", type=int, default=20,
                   help="Page cap for --keyword mode (default 20).")
    return p


if __name__ == "__main__":
    args = _parser().parse_args()

    # Keyword mode → single query, no year iteration.
    if args.keyword:
        session = get_session_with_retries()
        log.info(f"[insthyre] === scraping keyword={args.keyword!r} "
                 f"(max_pages={args.max_pages}) ===")
        try:
            s = scrape_one_year(session, year_bucket=None,
                                max_pages=args.max_pages, keyword=args.keyword)
        finally:
            try:
                session.close()
            except Exception:
                pass
        log.info(f"[insthyre] === RUN COMPLETE (keyword): "
                 f"keyword={args.keyword!r} pages={s['pages']} "
                 f"new_jobs={s['new_jobs']} new_alerts={s['new_alerts']} "
                 f"exit={s['early_exit']} ===")
        raise SystemExit(0)

    # Year-bucket mode (default).
    try:
        start, end = (int(x) for x in args.years.split("-"))
    except Exception:
        log.error(f"Invalid --years {args.years!r}; expected 'N-M'")
        raise SystemExit(2)
    if start < 0 or end > 39 or start > end:
        log.error(f"--years out of range: {start}-{end}")
        raise SystemExit(2)

    sleep_range = (0, args.inter_year_sleep) if args.inter_year_sleep else (0, 0)
    collect_job_links_to_db(
        year_start=start, year_end=end,
        max_pages_per_year=args.max_pages_per_year,
        inter_year_sleep_range=sleep_range,
    )
