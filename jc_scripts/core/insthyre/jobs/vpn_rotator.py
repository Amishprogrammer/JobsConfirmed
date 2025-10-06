import subprocess, time, random, os
import psutil
import requests
import logging
import sys

# ========================
# CONFIGURATION
# ========================
CONFIG_DIR = r"C:\\Program Files\\OpenVPN\\config"
CONFIGS = [
    "vpngate_public-vpn-100.opengw.net_tcp_443.ovpn",
    "vpngate_public-vpn-114.opengw.net_udp_1195.ovpn",
    "vpngate_public-vpn-161.opengw.net_udp_1195.ovpn",
    "vpngate_vpn941492224.opengw.net_udp_1864.ovpn",
    "vpngate_public-vpn-217.opengw.net_udp_1195.ovpn"
]

LOG_FILE = "vpn_rotator.log"

# ========================
# LOGGING
# ========================
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
console = logging.StreamHandler(sys.stdout)
console.setLevel(logging.INFO)
formatter = logging.Formatter("[%(levelname)s] %(message)s")
console.setFormatter(formatter)
logging.getLogger().addHandler(console)

# ========================
# HELPER FUNCTIONS
# ========================
def disconnect_vpn():
    """Kill all openvpn.exe processes."""
    for proc in psutil.process_iter(['name']):
        if proc.info['name'] and "openvpn.exe" in proc.info['name'].lower():
            try:
                proc.terminate()
                proc.wait(timeout=10)
                logging.info("Terminated openvpn.exe")
            except psutil.TimeoutExpired:
                proc.kill()
                logging.warning("Force killed openvpn.exe")

def ensure_directive(lines, directive, value):
    """Ensure a config line exists or overwrite it."""
    found = False
    for i, line in enumerate(lines):
        if line.lower().startswith(directive.lower()):
            lines[i] = f"{directive} {value}\n"
            found = True
            break
    if not found:
        lines.append(f"{directive} {value}\n")
    return lines

def patch_config(path):
    """Patch OpenVPN config with required settings."""
    with open(path, "r") as f:
        lines = f.readlines()

    lines = ensure_directive(lines, "data-ciphers", "AES-128-CBC")
    lines = ensure_directive(lines, "data-ciphers-fallback", "AES-128-CBC")
    # lines = ensure_directive(lines, "block-outside-dns", "")

    with open(path, "w") as f:
        f.writelines(lines)

    logging.info(f"Patched config {os.path.basename(path)}")

def connect_vpn(config):
    """Start OpenVPN process with given config."""
    path = os.path.join(CONFIG_DIR, config)
    patch_config(path)
    return subprocess.Popen(
        [r"C:\\Program Files\\OpenVPN\\bin\\openvpn.exe", "--config", path],
        creationflags=subprocess.CREATE_NEW_CONSOLE
        # stdout=subprocess.DEVNULL,
        # stderr=subprocess.DEVNULL
    )

def get_public_ip():
    """Try multiple APIs to fetch public IP."""
    urls = ["https://api.ipify.org", "https://ifconfig.me/ip", "https://ipinfo.io/ip"]
    for url in urls:
        try:
            return requests.get(url, timeout=10).text.strip()
        except Exception:
            continue
    return None

# ========================
# MAIN LOOP
# ========================
REAL_IP = get_public_ip()
previous_ip = REAL_IP
logging.info(f"Your real IP: {REAL_IP}")

try:
    while True:
        success = False
        tried = []

        while not success and len(tried) < len(CONFIGS):
            choice = random.choice([c for c in CONFIGS if c not in tried])
            tried.append(choice)

            disconnect_vpn()
            logging.info(f"Connecting with {choice}...")
            proc = connect_vpn(choice)

            time.sleep(20)  # wait for VPN to establish
            new_ip = get_public_ip()

            if new_ip and new_ip != REAL_IP and new_ip != previous_ip:
                previous_ip = new_ip
                logging.info(f"[SUCCESS] VPN connected! Current IP: {new_ip}")
                success = True
            else:
                logging.warning(f"[FAIL] VPN connection failed with {choice}")
                disconnect_vpn()
                time.sleep(5)

        if not success:
            logging.error("All VPN configs failed. Retrying in 60 seconds...")
            time.sleep(60)
        else:
            # Randomize interval (4–5.5 hours)
            wait_time = random.randint(14400, 19800)
            logging.info(f"Holding connection for {wait_time//3600}h {wait_time%3600//60}m")
            time.sleep(wait_time)

except KeyboardInterrupt:
    logging.info("Stopping script...")

finally:
    logging.info("Disconnecting VPN before exit...")
    disconnect_vpn()
    time.sleep(5)
    logging.info("VPN disconnected. Goodbye!")
