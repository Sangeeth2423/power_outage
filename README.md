# power_outage
Lightweight Python monitor for edge devices that detects power outages via heartbeat tracking and logs exact downtime. Fetches real time over HTTPS instead of NTP, so it works even when site firewalls block UDP-based time sync. Runs as a self-healing systemd service with auto-start on boot and auto-restart on crash.
