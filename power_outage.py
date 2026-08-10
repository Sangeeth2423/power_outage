import time
import datetime
import os
import email.utils
import urllib.request

HB = "heartbeat.txt"
LOG = "power_log.txt"

# If the gap since the last heartbeat is smaller than this,
# it's just a script/service restart glitch, not a real
# power-off event. Only log real outages.
STALE_THRESHOLD_SECONDS = 30

# HTTPS servers to pull the "Date" response header from.
# Used instead of NTP because some site firewalls allow
# outbound HTTPS (443) but block NTP (UDP 123).
TIME_SERVERS = [
    "https://www.google.com",
    "https://www.cloudflare.com",
    "https://www.microsoft.com",
]
TIME_MAX_RETRIES = 10
TIME_RETRY_DELAY_SECONDS = 5


def get_true_time():
    """
    Get real current time from an HTTPS server's Date response
    header, instead of trusting the local system clock at boot
    (which can be stale on boards without a battery-backed RTC).
    Falls back to the local clock only if every server and every
    retry fails.
    """
    for attempt in range(TIME_MAX_RETRIES):
        for url in TIME_SERVERS:
            try:
                req = urllib.request.Request(url, method="HEAD")
                with urllib.request.urlopen(req, timeout=5) as response:
                    date_header = response.headers.get("Date")
                    if date_header:
                        return email.utils.parsedate_to_datetime(date_header)
            except Exception as error:
                print(f"Time fetch from {url} failed: {error}")
        print(f"Retrying time fetch ({attempt + 1}/{TIME_MAX_RETRIES})...")
        time.sleep(TIME_RETRY_DELAY_SECONDS)
    print(
        "WARNING: could not reach any HTTPS server, "
        "falling back to local system clock (may be inaccurate)."
    )
    return datetime.datetime.now()


def log_power_event(off_time, on_time):
    downtime = on_time - off_time
    block = (
        "====================================================\n"
        f"Power OFF : {off_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Power ON  : {on_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Downtime  : {downtime}\n"
        "====================================================\n"
    )
    print(block)
    with open(LOG, "a") as log_file:
        log_file.write(block)


def write_heartbeat(timestamp):
    try:
        with open(HB, "w") as hb_file:
            hb_file.write(timestamp.isoformat())
    except Exception as error:
        print(f"Failed to write heartbeat: {error}")


def read_last_heartbeat():
    if not os.path.exists(HB):
        return None
    try:
        with open(HB, "r") as hb_file:
            raw = hb_file.read().strip()
        return datetime.datetime.fromisoformat(raw)
    except Exception as error:
        print(f"Could not read heartbeat file: {error}")
        return None


def main():
    # get_true_time() returns a timezone-aware UTC datetime (from
    # the HTTP Date header). Convert to naive local time so it
    # matches heartbeat.txt's format and prints in local time.
    now = get_true_time()
    if now.tzinfo is not None:
        now = now.astimezone().replace(tzinfo=None)

    off = read_last_heartbeat()

    if off is not None:
        gap_seconds = (now - off).total_seconds()
        if gap_seconds > STALE_THRESHOLD_SECONDS:
            log_power_event(off, now)
        else:
            print(
                f"Gap of {gap_seconds:.1f}s is below "
                f"threshold, skipping log "
                f"(likely a restart, not real power loss)"
            )

    write_heartbeat(now)

    while True:
        write_heartbeat(datetime.datetime.now())
        time.sleep(5)


if __name__ == "__main__":
    main()
