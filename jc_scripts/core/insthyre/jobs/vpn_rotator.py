import subprocess, time, random, os
import glob
import psutil
import requests
import logging
import sys

from jc_scripts.core.platform_paths import (
    detect_openvpn_binary,
    detect_openvpn_config_dir,
    detect_openvpn_process_name,
)

# ========================
# CONFIGURATION
# ========================
CONFIG_DIR = detect_openvpn_config_dir() or ""
OPENVPN_BIN = detect_openvpn_binary()
OPENVPN_PROCESS = detect_openvpn_process_name()

# Auto-discover .ovpn configs in CONFIG_DIR; fall back to the original list
# if discovery turns up nothing (useful while seeding a new host).
if CONFIG_DIR and os.path.isdir(CONFIG_DIR):
    CONFIGS = sorted(os.path.basename(p) for p in glob.glob(os.path.join(CONFIG_DIR, "*.ovpn")))
else:
    CONFIGS = []
if not CONFIGS:
    CONFIGS = [
        "vpngate_public-vpn-100.opengw.net_tcp_443.ovpn",
        "vpngate_public-vpn-114.opengw.net_udp_1195.ovpn",
        "vpngate_public-vpn-161.opengw.net_udp_1195.ovpn",
        "vpngate_vpn941492224.opengw.net_udp_1864.ovpn",
        "vpngate_public-vpn-217.opengw.net_udp_1195.ovpn",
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
    """Kill all openvpn processes (process name is platform-specific)."""
    needle = OPENVPN_PROCESS.lower()
    for proc in psutil.process_iter(['name']):
        name = (proc.info.get('name') or '').lower()
        if name and needle in name:
            try:
                proc.terminate()
                proc.wait(timeout=10)
                logging.info(f"Terminated {OPENVPN_PROCESS}")
            except psutil.TimeoutExpired:
                proc.kill()
                logging.warning(f"Force killed {OPENVPN_PROCESS}")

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
    """Start OpenVPN process with given config (cross-platform)."""
    if not OPENVPN_BIN:
        raise RuntimeError(
            "openvpn binary not found. Install OpenVPN, set JC_OPENVPN_BINARY, "
            "or put the binary on PATH."
        )
    if not CONFIG_DIR:
        raise RuntimeError(
            "OpenVPN config directory not found. Set JC_OPENVPN_CONFIG_DIR or "
            "install configs to a standard location."
        )
    path = os.path.join(CONFIG_DIR, config)
    patch_config(path)
    popen_kwargs = {}
    if sys.platform.startswith("win"):
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    return subprocess.Popen([OPENVPN_BIN, "--config", path], **popen_kwargs)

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
def main():
    real_ip = get_public_ip()
    previous_ip = real_ip
    logging.info(f"Your real IP: {real_ip}")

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

                if new_ip and new_ip != real_ip and new_ip != previous_ip:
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


if __name__ == "__main__":
    main()
