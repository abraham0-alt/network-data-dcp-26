import os
import sqlite3
import matplotlib.pyplot as plt
import pandas as pd

# 1. Load CSV and store in SQLite
CSV_PATH = "data/networkdata.csv"
DB_PATH = "data/networkdata.db"
CHARTS_DIR = "charts"

os.makedirs(CHARTS_DIR, exist_ok=True)

df_raw = pd.read_csv(CSV_PATH)
conn = sqlite3.connect(DB_PATH)
df_raw.to_sql("speed_tests", conn, if_exists="replace", index=False)
df = pd.read_sql_query("SELECT * FROM speed_tests", conn)
conn.close()

# Clean text and numeric columns
for col in ["location", "network_name", "device", "tool"]:
    df[col] = df[col].astype(str).str.strip()

for col in ["download_mbps", "upload_mbps", "latency_ms"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["download_mbps", "upload_mbps", "latency_ms"])

# Parse time into time-of-day buckets
parsed_time = pd.to_datetime(df["time"].astype(str).str.strip(), format="mixed", errors="coerce")
df["hour"] = parsed_time.dt.hour


def categorize_time(h):
    if pd.isna(h):
        return "Unknown"
    if 6 <= h < 12:
        return "Morning (06:00-11:59)"
    elif 12 <= h < 18:
        return "Afternoon (12:00-17:59)"
    elif 20 <= h <= 23:
        return "Peak Evening (20:00-23:59)"
    else:
        return "Other Hours"


df["time_window"] = df["hour"].apply(categorize_time)

# -----------------------------
# Summary Outputs in Terminal

print(f"Loaded {len(df)} valid rows from {DB_PATH}\n")

print("--- Best Wi-Fi by Location (Avg Download Mbps) ---")
print(
    df.groupby(["location", "network_name"])[["download_mbps", "latency_ms"]]
    .mean()
    .round(2)
)

print("\n--- Speed & Latency by Time of Day ---")
order = [
    "Morning (06:00-11:59)",
    "Afternoon (12:00-17:59)",
    "Peak Evening (20:00-23:59)",
    "Other Hours",
]
print(
    df.groupby("time_window")[["download_mbps", "upload_mbps", "latency_ms"]]
    .mean()
    .reindex(order)
    .dropna()
    .round(2)
)

print("\n--- Speed & Latency by Device ---")
print(
    df.groupby("device")[["download_mbps", "upload_mbps", "latency_ms"]]
    .mean()
    .round(2)
)

# ---------
# Charts

# Chart 1: Best Wi-Fi by Location
wifi_loc = (
    df.groupby(["location", "network_name"])["download_mbps"]
    .mean()
    .unstack(fill_value=0)
)
ax1 = wifi_loc.plot(kind="bar", figsize=(9, 5))
ax1.set_title("Average Download Speed by Wi-Fi Network and Location")
ax1.set_xlabel("Location")
ax1.set_ylabel("Average Download Speed (Mbps)")
ax1.legend(title="Network")
plt.xticks(rotation=25, ha="right")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/best_wifi_by_location.png", dpi=150)
plt.close()

# Chart 2: Speed Across Time of Day
time_summary = (
    df.groupby("time_window")["download_mbps"]
    .mean()
    .reindex(order)
    .dropna()
)
ax2 = time_summary.plot(kind="bar", figsize=(8, 5))
ax2.set_title("Average Download Speed Across Time of Day")
ax2.set_xlabel("Time Window")
ax2.set_ylabel("Average Download Speed (Mbps)")
plt.xticks(rotation=20, ha="right")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/speed_by_time_of_day.png", dpi=150)
plt.close()

# Chart 3: Tool Comparison
tool_summary = df.groupby("tool")[["download_mbps", "upload_mbps"]].mean()
ax3 = tool_summary.plot(kind="bar", figsize=(7, 5))
ax3.set_title("Average Speed by Testing Tool")
ax3.set_xlabel("Testing Tool")
ax3.set_ylabel("Speed (Mbps)")
ax3.legend(["Download (Mbps)", "Upload (Mbps)"])
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/speed_by_tool.png", dpi=150)
plt.close()

# Chart 4: Average Latency by Network
latency_net = df.groupby("network_name")["latency_ms"].mean().sort_values()
ax4 = latency_net.plot(kind="bar", figsize=(8, 5))
ax4.set_title("Average Latency by Wi-Fi Network")
ax4.set_xlabel("Network")
ax4.set_ylabel("Average Latency (ms)")
plt.xticks(rotation=20, ha="right")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/latency_by_network.png", dpi=150)
plt.close()

# Chart 5: Device Impact on Wi-Fi Speeds
device_summary = df.groupby("device")[["download_mbps", "upload_mbps"]].mean()
ax5 = device_summary.plot(kind="bar", figsize=(8, 5))
ax5.set_title("Average Wi-Fi Speed by Connected Device")
ax5.set_xlabel("Device")
ax5.set_ylabel("Average Speed (Mbps)")
ax5.legend(["Download (Mbps)", "Upload (Mbps)"])
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/speed_by_device.png", dpi=150)
plt.close()

print(f"\nCharts saved to '{CHARTS_DIR}/'.")


# -------------------------
# Interactive CLI Explorer

def pick_from_list(series, label):
    options = sorted(series.dropna().unique())
    if not options:
        print(f"No {label} values found.")
        return None
    print(f"\nAvailable {label}s:")
    for idx, val in enumerate(options, start=1):
        print(f"  {idx}. {val}")
    choice = input(f"Enter number or exact {label} name: ").strip()
    if choice.isdigit():
        num = int(choice)
        if 1 <= num <= len(options):
            return options[num - 1]
    for val in options:
        if val.lower() == choice.lower():
            return val
    print("Invalid selection.")
    return None


def show_subset(subset, title):
    if subset.empty:
        print("\nNo matching rows found.")
        return
    print(f"\n=== {title} ({len(subset)} rows) ===")
    print(
        subset[["date", "time", "location", "network_name", "device", "tool", "download_mbps", "upload_mbps", "latency_ms"]]
        .to_string(index=False)
    )
    print("\nSummary Averages:")
    print(
        subset[["download_mbps", "upload_mbps", "latency_ms"]]
        .mean()
        .round(2)
        .to_string()
    )


while True:
    print("\n=== Interactive Data Explorer ===")
    print("1. Filter by Wi-Fi network")
    print("2. Filter by location")
    print("3. Filter by device")
    print("4. Filter by date (YYYY-MM-DD)")
    print("5. Show slowest download tests (bottom 5)")
    print("6. Exit")

    action = input("Choose an option (1-6): ").strip()

    if action == "1":
        net = pick_from_list(df["network_name"], "network")
        if net:
            show_subset(df[df["network_name"] == net], f"Network: {net}")
    elif action == "2":
        loc = pick_from_list(df["location"], "location")
        if loc:
            show_subset(df[df["location"] == loc], f"Location: {loc}")
    elif action == "3":
        dev = pick_from_list(df["device"], "device")
        if dev:
            show_subset(df[df["device"] == dev], f"Device: {dev}")
    elif action == "4":
        target_date = input("Enter date (YYYY-MM-DD): ").strip()
        show_subset(df[df["date"].astype(str).str.strip() == target_date], f"Date: {target_date}")
    elif action == "5":
        slowest = df.nsmallest(5, "download_mbps")
        show_subset(slowest, "5 Slowest Download Speeds")
    elif action == "6":
        print("Exiting explorer.")
        break
    else:
        print("Please enter a number from 1 to 6.")