import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime

WEBHOOK_URL = os.environ["IPO_WEBHOOK_URL"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def parse_date(txt):
    txt = txt.replace("T", "").strip()
    for fmt in ("%d %b %Y", "%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(txt, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""

def fetch_ipo_data():
    records = []
    for url, default_status in [
        ("https://www.ipomarket.in/ipo/open", "Live"),
        ("https://www.ipomarket.in/ipo/upcoming", "Upcoming"),
    ]:
        res = requests.get(url, headers=HEADERS, timeout=25)
        if res.status_code != 200:
            continue
        soup = BeautifulSoup(res.text, "html.parser")
        for tbl in soup.find_all("table"):
            prev = tbl.find_previous(["h2", "h3", "div"])
            cat = "SME" if (prev and "sme" in prev.get_text(strip=True).lower()) else "Mainboard"
            for tr in tbl.select("tbody tr"):
                cols = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                if len(cols) < 6:
                    continue
                records.append({
                    "Status": default_status,
                    "Company": cols[0].strip(),
                    "Category": cat,
                    "PriceBand": cols[3] or "TBA",
                    "LotSize": "TBA",
                    "IssueSize": cols[4] or "TBA",
                    "OpenDate": parse_date(cols[1]),
                    "CloseDate": parse_date(cols[2]),
                    "AllotmentDate": "",
                    "ListingDate": "",
                    "GMP": cols[5] or "₹0 (0.00%)",
                    "Subscription": "Live" if default_status == "Live" else f"Opens {cols[1]}",
                    "ListingPriceGain": "-",
                    "CompanyInfo": f"{cat} IPO"
                })
    return records

if __name__ == "__main__":
    data = fetch_ipo_data()
    if not data:
        raise SystemExit("No IPO rows fetched; skipping sheet overwrite.")
    resp = requests.post(WEBHOOK_URL, json={"records": data}, timeout=30)
    print("Sheet Response:", resp.status_code, resp.text)
