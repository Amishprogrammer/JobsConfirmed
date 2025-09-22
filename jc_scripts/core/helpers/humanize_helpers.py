import random, time, datetime

def human_sleep(a=2, b=5):
    """Randomized human-like delay"""
    time.sleep(random.uniform(a, b))

def human_scroll(driver, steps=3):
    """Scroll slowly like a human"""
    for _ in range(steps):
        driver.execute_script(f"window.scrollBy(0,{random.randint(100,300)});")
        human_sleep(1, 3)