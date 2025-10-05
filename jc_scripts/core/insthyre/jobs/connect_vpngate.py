# connect_vpngate.py
import requests
import pandas as pd
import io
import base64
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_vpngate_servers():
    """
    Fetches the list of available VPN servers from VPNGate.
    """
    try:
        api_url = "http://www.vpngate.net/api/iphone/"
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        
        csv_data = response.text
        header_line = "*vpn_servers"
        csv_content = csv_data[csv_data.find(header_line):].strip()
        
        # Replace header with CSV column names for pandas
        csv_content = csv_content.replace(
            header_line,
            "#HostName,IP,Score,Ping,Speed,CountryLong,CountryShort,NumVpnSessions,Uptime,TotalUsers,TotalTraffic,LogType,Operator,Message,OpenVPN_ConfigData_Base64"
        )
        
        df = pd.read_csv(io.StringIO(csv_content))
        return df
        
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to fetch server list: {e}")
        return None
    except Exception as e:
        logging.error(f"An error occurred while parsing server data: {e}")
        return None

def find_best_server(country_code="JP"):
    """
    Finds the best server for a given country based on score and speed.
    """
    servers_df = get_vpngate_servers()
    if servers_df is None or servers_df.empty:
        logging.error("Could not retrieve any servers.")
        return None
        
    logging.info(f"Searching for servers in: {country_code.upper()}")
    
    target_servers = servers_df[servers_df['CountryShort'].str.lower() == country_code.lower()]
    target_servers = target_servers.dropna(subset=['OpenVPN_ConfigData_Base64'])
    
    if target_servers.empty:
        logging.warning(f"No servers found for {country_code.upper()}. Try another code (e.g., US, KR, GB).")
        return None
        
    target_servers = target_servers.sort_values(by=['Score', 'Speed'], ascending=[False, False])
    
    return target_servers.iloc[0]

def save_config_file(server):
    """
    Decodes the Base64 config data and saves it to a .ovpn file.
    """
    try:
        config_data_base64 = server['OpenVPN_ConfigData_Base64']
        decoded_config = base64.b64decode(config_data_base64).decode('utf-8')
        
        # Add a line to prevent DNS leaks if not already present
        if "block-outside-dns" not in decoded_config:
            decoded_config += "\nblock-outside-dns"

        output_filename = "vpngate_config.ovpn"
        with open(output_filename, "w") as f:
            f.write(decoded_config)
            
        logging.info(f"Saved config for {server['CountryLong']} ({server['IP']}) → {output_filename}")
        return output_filename
        
    except Exception as e:
        logging.error(f"Failed to save config file: {e}")
        return None

if __name__ == "__main__":
    target_country = "US"  # Change this to JP, KR, GB, DE etc.
    
    logging.info("Starting VPNGate connector...")
    best_server = find_best_server(target_country)
    
    if best_server is not None:
        save_config_file(best_server)
