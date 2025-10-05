import subprocess, time, random, os
import psutil
import requests
import signal
import sys

CONFIG_DIR = r"C:\\Program Files\\OpenVPN\\config"
CONFIGS = [
    "vpngate_public-vpn-100.opengw.net_tcp_443.ovpn",
    "vpngate_public-vpn-114.opengw.net_udp_1195.ovpn",
    "vpngate_public-vpn-161.opengw.net_udp_1195.ovpn"
]

def disconnect_vpn():
    for proc in psutil.process_iter(['name']):
        if proc.info['name'] and "openvpn.exe" in proc.info['name'].lower():
            proc.kill()

def connect_vpn(config):
    path = os.path.join(CONFIG_DIR, config)
    return subprocess.Popen([
        r"C:\\Program Files\\OpenVPN\\bin\\openvpn.exe",
        "--config", path
    ], creationflags=subprocess.CREATE_NEW_CONSOLE)

def get_public_ip():
    try:
        return requests.get("https://api.ipify.org", timeout=10).text.strip()
    except Exception:
        return None

REAL_IP = get_public_ip()
previous_ip = get_public_ip()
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

            time.sleep(15)  # wait for VPN to establish
            new_ip = get_public_ip()

            if new_ip and new_ip != REAL_IP and previous_ip!=new_ip:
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
            # Wait 5 hours before switching
            time.sleep(18000)

except KeyboardInterrupt:
    print("\n[INFO] Stopping script...")

finally:
    print("[INFO] Disconnecting VPN before exit...")
    disconnect_vpn()
    time.sleep(15)
    print("[INFO] VPN disconnected. Goodbye!")
