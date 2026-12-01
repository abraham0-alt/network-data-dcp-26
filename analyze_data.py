import os
import sqlite3
import matplotlib.pyplot as plt
import pandas as pd

# 1. Load CSV and store in SQLite
CSV_PATH = "data/network_data.csv"
DB_PATH = "data/network_data.db"
CHARTS_DIR = "charts"

os.makedirs(CHARTS_DIR, exist_ok=True)

df_raw = pd.read_csv(CSV_PATH)
conn = sqlite3.connect(DB_PATH)
df_raw.to_sql("speed_tests", conn, if_exists="replace", index=False)
df = pd.read_sql_query("SELECT * FROM speed_tests", conn)
conn.close()

# Clean text columns and numeric columns
for col in ["location", "network_name", "device", "tool"]:
    df[col] = df[col].astype(str).str.strip()

for col in ["download_mbps", "upload_mbps", "latency_ms"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["download_mbps", "upload_mbps", "latency_ms"])

# Parse time for evening vs. morning/afternoon analysis
df["hour"] = pd.to_datetime(df["time"], format="%H:%M", errors="coerce").dt.hour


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

# ---------------------------------------------------------
# Chart 1: Best Wi-Fi (Average Download Speed) by Location
# ---------------------------------------------------------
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

# ---------------------------------------------------------
# Chart 2: Peak Evening vs. Morning/Afternoon Download Speed
# ---------------------------------------------------------
order = [
    "Morning (06:00-11:59)",
    "Afternoon (12:00-17:59)",
    "Peak Evening (20:00-23:59)",
    "Other Hours",
]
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

# ---------------------------------------------------------
# Chart 3: Tool Comparison (Google Speed Test vs Speedtest.net)
# ---------------------------------------------------------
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

print(f"Charts saved to '{CHARTS_DIR}/' folder.")