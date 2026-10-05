import subprocess
import sys
import time
from jc_scripts.core.logger import log

def install_package(pkg):
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", pkg],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return True, result.stdout.decode()
    except subprocess.CalledProcessError as e:
        return False, e.stderr.decode()

def install_requirements(file_path):
    with open(file_path, 'r') as f:
        packages = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    success = []
    failed_once = []
    failed_twice = []

    for pkg in packages:
        log.info(f"Installing {pkg} (1st attempt)...")
        ok, msg = install_package(pkg)
        if ok:
            log.info(f"✓ Successfully installed: {pkg}")
            success.append(pkg)
        else:
            log.warning(f"✗ Failed to install {pkg} on first attempt.")
            failed_once.append((pkg, msg))

    # Retry failed packages once
    for pkg, _ in failed_once:
        log.info(f"Retrying {pkg} (2nd attempt)...")
        time.sleep(1) # Optional: slight delay between retries
        ok, msg = install_package(pkg)
        if ok:
            log.info(f"✓ Successfully installed on retry: {pkg}")
            success.append(pkg)
        else:
            log.warning(f"✗ Failed again: {pkg}")
            failed_twice.append((pkg, msg))

    log.info("Summary:")
    log.info("✅ Installed successfully:")
    for s in success:
        log.info(f" - {s}")
    log.info("❌ Failed permanently after 2 attempts:")
    for f, err in failed_twice:
        log.error(f" - {f}: {err.splitlines()[0] if err else 'Unknown error'}")

# Replace with the actual path if necessary
# install_requirements('jc_scripts\\requirements.txt') # for windows
install_requirements('jc_scripts/requirements.txt') # for macOS/Linux