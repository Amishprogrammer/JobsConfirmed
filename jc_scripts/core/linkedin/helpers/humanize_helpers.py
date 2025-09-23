import random, time
from jc_scripts.core.logger import log
def human_sleep(a=2, b=5):
    """Randomized human-like delay"""
    time.sleep(random.uniform(a, b))

def human_scroll(driver, steps=3):
    """Scroll slowly like a human"""
    log.info(f"Human scrolling {steps} steps")
    for _ in range(steps):
        driver.execute_script(f"window.scrollBy(0,{random.randint(100,300)});")
        human_sleep(1, 3)