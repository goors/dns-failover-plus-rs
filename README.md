# Plus.rs DNS Failover Engine

A lightweight Python failover script for Plus.rs (cPanel/mdns) DNS clusters. It monitors a priority-ordered pool of IPs and keeps your DNS records in sync with the healthiest node.

## Why this exists
Standard DNS failover tools often fail with cPanel APIs because of FQDN handling. This script solves the Doubling Record bug (domain.com.domain.com) by forcing absolute trailing dots.

## Configuration
Modify these constants in the script:
- IP_POOL: List IPs from highest priority to lowest.
- ANCHORS: List your root domains.

## Getting Started

1. Requirements:
   Install requests: pip install requests

2. Environment Variables:
   Set your credentials:
   export PLUS_USER="your-email@example.com"
   export PLUS_PASS="your-password"

3. Run:
   python failover.py

## The Dot Logic
If you update cPanel without a trailing dot, it appends your domain name again. We use this fix:

forced_fqdn = f"{clean_name}." if not raw_name.endswith('.') else raw_name

## Logic Flow
- Health Check: Pings each IP in IP_POOL via HTTP.
- Priority Election: Picks the best surviving IP.
- Discovery: Fetches zones to find service and domain IDs.
- Sync: Only updates if the DNS is currently pointing to the wrong IP.

## Disclaimer
Set your DNS TTL to 300 or 600 seconds in the Plus.rs portal for fast propagation.