import random, time, datetime
from zoneinfo import ZoneInfo
from jc_scripts.core.logger import log

BREAK_MINUTES_MIN = 5
BREAK_MINUTES_MAX = 15


def human_sleep(a=2, b=5):
    """Randomized human-like delay"""
    sleep = random.uniform(a, b)
    print(f"sleeping for {sleep} seconds")
    time.sleep(sleep)

def human_scroll(driver, steps=5):
    """Scroll slowly like a human"""
    log.info(f"Human scrolling {steps} steps")
    for _ in range(steps):
        driver.execute_script(f"window.scrollBy(0,{random.randint(100,300)});")
        human_sleep(1, 3)

def take_long_break():
    log.info(datetime.datetime.now(ZoneInfo("Asia/Kolkata")))
    """Simulates a user taking a long break between sessions."""
    break_minutes = random.uniform(BREAK_MINUTES_MIN, BREAK_MINUTES_MAX)
    break_seconds = break_minutes * 60
    end_time = datetime.datetime.now(ZoneInfo("Asia/Kolkata")) + datetime.timedelta(seconds=break_seconds)

    log.info(f"\n--- BATCH COMPLETE ---")
    log.info(f"[~] Taking a long break for {break_minutes:.2f} minutes.")
    log.info(f"[~] Will resume at: {end_time} UTC")

    time.sleep(break_seconds)

def random_browsing_action(driver):
    """Performs a random action to break the repetitive pattern."""
    if random.random() < 0.25: # 25% chance to perform a random action
        log.info("[~] Performing a random humanizing action...")
        driver.execute_script("window.scrollBy(0, arguments[0]);", random.randint(-300, 300))
        human_sleep(4, 7)