import re
import os
import pickle
import argparse
import datetime
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from openpyxl import Workbook, load_workbook
from selenium.common.exceptions import NoSuchElementException
from jc_scripts.core.linkedin.helpers import SKIP_CLASSES
from jc_scripts.core.linkedin.helpers.humanize_helpers import human_scroll, human_sleep
from jc_scripts.core.linkedin.helpers.browser_helpers import scroll_and_click_jobs, linkedin_login, create_driver, use_cookies_or_login
from jc_scripts.core import LINKEDIN_MAIL, LINKEDIN_PASSWORD

def collect_job_links_to_file(driver, JOB_FILE="jobs.xlsx", key = ["developer"]):
    latest_flag = ''
    under_10 = ''
    ease_apply = ''
    latest_flag = 'f_TPR=r3600&'
    under_10 = 'f_EA=true&'
    experience_flag = 'f_E=1%2C2&'
    # ease_apply = 'f_AL=true&'
    search_url = f"https://www.linkedin.com/jobs/search-results/?{experience_flag}{latest_flag}{under_10}{ease_apply}keywords={'%20'.join(key)}&origin=JOB_SEARCH_PAGE_JOB_FILTER"
    driver.get(search_url)
    human_sleep(5, 8)
    if os.path.exists(JOB_FILE):
        wb = load_workbook(JOB_FILE)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.append(["Job Title", "Company", "Location", "Job Link"])
        wb.save(JOB_FILE)
    header = [cell.value for cell in ws[1]]
    jobid_idx = header.index("Job Link")
    seen_jobs = dict()
    for row in ws.iter_rows(min_row=2, values_only=True):
        job_id = row[jobid_idx]
        if job_id:
            seen_jobs[int(re.sub(r'[\D]+','',job_id))] = ''
    count = 0
    while True:
        print(f"\n[+] Starting new results page...{count}")
        page_new_jobs = 0
        for _ in range(1):
            scroll_and_click_jobs(driver, iterations=5, delay=(1, 3))
            human_sleep()
            job_cards = driver.find_elements(By.XPATH, "//div[@data-job-id]")
            new_jobs_found = 0
            print("[+] Number of job_cards",len(job_cards))
            for card in job_cards:
                try:
                    job_id = card.get_attribute("data-job-id")
                    clean_link = f"https://www.linkedin.com/jobs/view/{job_id}"
                    try:
                        title_el = card.find_element(
                            By.XPATH,
                            ".//div[contains(@class,'artdeco-entity-lockup__title') or contains(@class,'job-card-job-posting-card-wrapper__title')]"
                        )
                        try:
                            hidden_text = title_el.find_element(By.CSS_SELECTOR, ".visually-hidden").text.strip()
                            title = hidden_text if hidden_text else title_el.text.strip()
                        except:
                            title = title_el.text.strip()
                    except:
                        title = "N/A"
                    try:
                        company = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__subtitle").text.strip()
                    except:
                        company = "N/A"
                    try:
                        location = card.find_element(By.CSS_SELECTOR, ".artdeco-entity-lockup__caption").text.strip()
                    except:
                        location = "N/A"
                    if job_id and int(job_id) not in seen_jobs:
                        seen_jobs[int(job_id)] = ''
                        ws.append([title, company, location, clean_link])
                        wb.save(JOB_FILE)
                        new_jobs_found += 1
                        count += 1
                except Exception as e:
                    print(f"[-] Error parsing job: {e}")
            page_new_jobs += new_jobs_found
            print(f"[✔] Found {new_jobs_found} new jobs this page. Total seen: {len(seen_jobs)}.")

        try:
            next_button = driver.find_element(By.XPATH, "//button[@aria-label='View next page']")
            if next_button.is_displayed() and next_button.is_enabled():
                print("[+] Clicking 'Next page'...")
                next_button.click()
                human_sleep(4, 7)
            else:
                print("[-] 'Next page' button not clickable. Ending scrape.")
                break
        except NoSuchElementException:
            print("[-] No 'Next page' button found. Ending scrape.")
            break
    wb.close()
    print(f"\n[✔] Done collecting jobs. Saved {count} entries to '{JOB_FILE}'.")

def create_driver(session_id):
    options = uc.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("--headless=new")
    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")
    options.add_argument("--wm-window-animations-disabled")
    profile_dir = os.path.join(os.getcwd(), f"profile_{session_id}")
    options.user_data_dir = profile_dir  
    driver_exe_dir = os.path.join(os.getcwd(), f"uc_driver_{session_id}")
    os.makedirs(driver_exe_dir, exist_ok=True)
    return uc.Chrome(version_main=139, options=options), options


def main(session_id, keyword='system design,python developer,data engineer'):
    driver, options = create_driver(session_id)
    try:
        print("Trying to login")
        use_cookies_or_login(driver, LINKEDIN_MAIL, LINKEDIN_PASSWORD, session_id, options)
        print("Login Successful")
        keyword = keyword.split(',')
        for key in keyword:
            print(f"=== Step 1: Collecting jobs... === {key}")
            search_key = key.split()
            JOB_FILE = f"/Users/amishsingh/Downloads/custom_scripts/excel_sheets/{''.join(search_key)+datetime.datetime.strftime(datetime.datetime.now(),'%d_%m_%Y')}.xlsx"
            collect_job_links_to_file(driver, JOB_FILE, key=search_key)
    finally:
        driver.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run LinkedIn scraper with custom profile")
    parser.add_argument("--session-id", type=int, default=1, help="Session ID for Chrome profile")
    parser.add_argument("--keywords", type=str, default=1, help="Keywords , split")
    args = parser.parse_args()
    main(args.session_id, args.keywords)

# https://www.linkedin.com/jobs/search/?currentJobId=4303586078&origin=CLASSIC_SEARCH_MODE_FROM_SEMANTIC

# https://www.linkedin.com/jobs/search/?currentJobId=4272491692&f_E=1%2C2&origin=JOB_SEARCH_PAGE_JOB_FILTER