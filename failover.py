import os
import requests
import time

# --- CONFIGURATION ---
IP_POOL = []

ANCHORS = []

class PlusFailover:
    def __init__(self):
        self.user = os.getenv("PLUS_USER", "")
        self.pw = os.getenv("PLUS_PASS", "")
        self.base_url = "https://portal.plus.rs/api"
        self.last_synced_ip = None  # Track state to reduce API noise

    def get_best_available_ip(self):
        """Returns the first IP from the pool that responds to HTTP."""
        for ip in IP_POOL:
            try:
                # 3s timeout for fast switching
                requests.get(f"http://{ip}", timeout=3)
                return ip
            except:
                continue
        return None

    def update_dns(self, target_ip):
        # If we already synced this IP in the previous loop, just report and skip
        if self.last_synced_ip == target_ip:
            print(f"--- [OK] DNS already synced to {target_ip} ---")
            return

        print(f"🔄 SYNC START: Targeting {target_ip}...")

        try:
            data = requests.get(f"{self.base_url}/dns", auth=(self.user, self.pw)).json()
            zones = data.get('zones', [])
        except Exception as e:
            print(f"❌ Error fetching zones: {e}")
            return

        all_zones_synced = True
        for zone in zones:
            zone_name = zone['name']
            if zone_name not in ANCHORS:
                continue

            s_id = zone['service_id']
            z_id = zone['domain_id']

            try:
                z_url = f"{self.base_url}/service/{s_id}/dns/{z_id}"
                zone_details = requests.get(z_url, auth=(self.user, self.pw)).json()
                records = zone_details.get('records', [])
            except Exception as e:
                print(f"⚠️ Error fetching zone {zone_name}: {e}")
                all_zones_synced = False
                continue

            for rec in records:
                raw_name = rec.get('name', '')
                clean_name = raw_name.rstrip('.')
                is_root = clean_name in ["@", "", zone_name]

                if rec.get('type') == 'A' and is_root:
                    current_ip = rec.get('content')

                    if current_ip == target_ip:
                        print(f"✅ {zone_name} is already pointing to {target_ip}")
                        continue

                    if current_ip in IP_POOL:
                        print(f"🎯 SHIFTING {zone_name}: {current_ip} -> {target_ip}")

                        update_url = f"{self.base_url}/service/{s_id}/dns/{z_id}/records/{rec['id']}"
                        forced_fqdn = f"{clean_name}." if not raw_name.endswith('.') else raw_name

                        payload = {
                            "service_id": s_id,
                            "zone_id": z_id,
                            "record_id": rec['id'],
                            "name": forced_fqdn,
                            "type": "A",
                            "content": target_ip,
                            "ttl": 300
                        }

                        res = requests.put(update_url, auth=(self.user, self.pw), json=payload)
                        if res.status_code != 200:
                            print(f"❌ API Error for {zone_name}: {res.text}")
                            all_zones_synced = False

        # If we successfully finished the loop, update our state
        if all_zones_synced:
            self.last_synced_ip = target_ip
            print(f"✨ Global DNS sync to {target_ip} complete.")

    def run(self):
        print(f"🚀 Failover Engine Online. Priority: {IP_POOL}")

        while True:
            best_ip = self.get_best_available_ip()

            if best_ip:
                if best_ip != IP_POOL[0]:
                    print(f"🚨 ALERT: Primary {IP_POOL[0]} is DOWN. Best available: {best_ip}")

                self.update_dns(best_ip)
            else:
                print("💀 CRITICAL: NO IPS IN POOL ARE RESPONDING!")
                self.last_synced_ip = None # Reset state so it tries again immediately when one comes back

            time.sleep(30)

if __name__ == "__main__":
    PlusFailover().run()