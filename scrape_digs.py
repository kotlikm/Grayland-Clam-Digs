"""Save WDFW's Twin Harbors razor clam dig dates to digs.json."""
import datetime, json, re, sys
import requests
from bs4 import BeautifulSoup

URL = "https://wdfw.wa.gov/fishing/shellfishing-regulations/razor-clams"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DIG = re.compile(r"^([A-Z][a-z]+)\.? (\d{1,2}), \w+day, (\d{1,2})(?::(\d\d))? ([ap])\.m\.; *"
                 r"(-?\d+(?:\.\d+)?) feet; *(.*)$")

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    page = soup.get_text(" ")
    found = re.search(r"\b([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (20\d\d)\b\s*Contact", page)
    if not found:
        raise ValueError("no announcement date found")
    month0, year0 = MONTHS.index(found[1].lower()) + 1, int(found[3])
    updated = datetime.date(year0, month0, int(found[2])).isoformat()

    status, digs = None, []
    for el in soup.find_all(["p", "li"]):
        text = " ".join(el.get_text().split()).replace("\u2212", "-").replace("\u2013", "-")
        if "proceed as scheduled" in text:
            status = "approved"
        elif "tentative dates" in text:
            status = "tentative"
        if el.name != "li" or not status:
            continue
        m = DIG.match(text)
        if not m:
            if "Twin Harbors" in text and "feet" in text:
                raise ValueError("could not read line: " + text)
            continue
        if "Twin Harbors" not in m[7]:
            continue
        month = MONTHS.index(m[1][:3].lower()) + 1
        date = datetime.date(year0 + (month < month0), month, int(m[2]))
        hour = int(m[3]) % 12 + (12 if m[5] == "p" else 0)
        digs.append({"date": date.isoformat(), "time": f"{hour:02d}:{m[4] or '00'}",
                     "feet": float(m[6]), "status": status})
    if not digs:
        raise ValueError("no Twin Harbors dates found")
    return {"updated": updated, "digs": digs}

if __name__ == "__main__":
    try:
        r = requests.get(URL, timeout=30, headers={"User-Agent": "tide-chart-hobby-project"})
        r.raise_for_status()
        data = parse(r.text)
    except Exception as e:
        sys.exit(f"Kept the old digs.json: {e}")
    data["checked"] = datetime.date.today().isoformat()
    with open("digs.json", "w") as f:
        json.dump(data, f, indent=1)
    print(f"Saved {len(data['digs'])} dates")
