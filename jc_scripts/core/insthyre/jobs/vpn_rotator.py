# "vpngate_public-vpn-114.opengw.net_udp_1195.ovpn",
import subprocess
import time
import random
import os
import psutil
import requests
import signal
import sys

CONFIG_DIR = r"C:\Program Files\OpenVPN\config"
CONFIGS = [
    "vpngate_public-vpn-100.opengw.net_tcp_443.ovpn",
    "vpngate_public-vpn-161.opengw.net_udp_1195.ovpn",
    "vpngate_vpn941492224.opengw.net_udp_1864.ovpn",
    "vpngate_public-vpn-217.opengw.net_udp_1195.ovpn"
]

OPENVPN_PATH = r"C:\Program Files\OpenVPN\bin\openvpn.exe"

def disconnect_vpn():
    """Terminate all running OpenVPN processes."""
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and "openvpn.exe" in proc.info['name'].lower():
                proc.terminate()
                proc.wait(timeout=10)
        except Exception:
            proc.kill()

def connect_vpn(config_file):
    """Start OpenVPN with the given config and return the process."""
    path = os.path.join(CONFIG_DIR, config_file)
    return subprocess.Popen(
        [OPENVPN_PATH, "--config", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NEW_CONSOLE
    )

def get_public_ip():
    """Return current public IP or None if failed."""
    try:
        return requests.get("https://api.ipify.org", timeout=10).text.strip()
    except Exception:
        return None

def wait_for_ip_change(real_ip, timeout=60):
    """Wait until the public IP changes or timeout occurs."""
    start = time.time()
    while time.time() - start < timeout:
        new_ip = get_public_ip()
        if new_ip and new_ip != real_ip:
            return new_ip
        time.sleep(5)
    return None

def main():
    REAL_IP = get_public_ip()
    if not REAL_IP:
        print("[ERROR] Cannot get real IP. Check your network.")
        return

    previous_ip = REAL_IP
    print(f"Your real IP: {REAL_IP}")

    try:
        while True:
            success = False
            tried = []

            while not success and len(tried) < len(CONFIGS):
                choice = random.choice([c for c in CONFIGS if c not in tried])
                tried.append(choice)

                disconnect_vpn()
                print(f"\n[INFO] Connecting with {choice}...")
                proc = connect_vpn(choice)

                new_ip = wait_for_ip_change(REAL_IP, timeout=60)
                if new_ip and new_ip != previous_ip:
                    previous_ip = new_ip
                    print(f"[SUCCESS] VPN connected! Current IP: {new_ip}")
                    success = True
                else:
                    print(f"[FAIL] VPN connection failed with {choice}")
                    disconnect_vpn()

            if not success:
                print("[ERROR] All VPN configs failed. Retrying in 60 seconds...")
                time.sleep(60)
            else:
                # Wait 3 hours before switching VPN
                print("[INFO] Waiting 3 hours before next switch...")
                time.sleep(10800)

    except KeyboardInterrupt:
        print("\n[INFO] Stopping script...")

    finally:
        print("[INFO] Disconnecting VPN before exit...")
        disconnect_vpn()
        time.sleep(5)
        print("[INFO] VPN disconnected. Goodbye!")

if __name__ == "__main__":
    main()
