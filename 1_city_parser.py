import json
import time
import requests
import random

CITY = "Vyshhorod, Kyiv Oblast, Ukraine"

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; armastreet-bot/1.0)"
}


# ---------------------------
# 1. GET BBOX
# ---------------------------
def get_bbox():
    r = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": CITY, "format": "jsonv2", "limit": 1},
        headers=HEADERS,
        timeout=60
    )
    r.raise_for_status()
    data = r.json()[0]

    south, north, west, east = map(float, data["boundingbox"])

    pad = 0.02

    return {
        "s": south - pad,
        "w": west - pad,
        "n": north + pad,
        "e": east + pad
    }


# ---------------------------
# 2. QUERY BUILDER
# ---------------------------
def build_query(bbox, layer):
    s, w, n, e = bbox["s"], bbox["w"], bbox["n"], bbox["e"]

    queries = {
        "roads": f"""
[out:json][timeout:180];
way["highway"]({s},{w},{n},{e});
out tags center;
""",

        "buildings": f"""
[out:json][timeout:180];
way["building"]({s},{w},{n},{e});
out tags center;
""",

        "water": f"""
[out:json][timeout:180];
(
way["natural"="water"]({s},{w},{n},{e});
way["waterway"]({s},{w},{n},{e});
);
out tags center;
""",

        "landuse": f"""
[out:json][timeout:180];
way["landuse"]({s},{w},{n},{e});
out tags center;
"""
    }

    return queries[layer]


# ---------------------------
# 3. SAFE REQUEST
# ---------------------------
def safe_request(query, max_retries=6):
    last_error = None

    for attempt in range(max_retries):
        url = random.choice(OVERPASS_URLS)

        try:
            print(f"[overpass] try {attempt+1}/{max_retries}")

            r = requests.get(
                url,
                params={"data": query},
                headers=HEADERS,
                timeout=180
            )

            if r.status_code == 429:
                wait = 10 + attempt * 5
                print(f"[429] rate limit → sleep {wait}s")
                time.sleep(wait)
                continue

            if r.status_code == 504:
                wait = 15 + attempt * 5
                print(f"[504] timeout → sleep {wait}s")
                time.sleep(wait)
                continue

            r.raise_for_status()
            return r.json()

        except Exception as e:
            last_error = e
            wait = 5 + attempt * 2
            print(f"[error] {e} → sleep {wait}s")
            time.sleep(wait)

    raise Exception(f"Overpass failed: {last_error}")


# ---------------------------
# 4. FETCH LAYER (MISSING BEFORE!)
# ---------------------------
def fetch_layer(layer, bbox):
    query = build_query(bbox, layer)

    print(f"\n[fetching] {layer}")

    data = safe_request(query)

    elements = data.get("elements", [])

    print(f"[done] {layer}: {len(elements)}")

    time.sleep(random.uniform(8, 15))  # 🔥 anti-ban delay

    return elements


# ---------------------------
# 5. MAIN
# ---------------------------
if __name__ == "__main__":

    bbox = get_bbox()

    result = {
        "city": CITY,
        "bbox": bbox,
        "layers": {}
    }

    for layer in ["roads", "buildings", "water", "landuse"]:
        result["layers"][layer] = fetch_layer(layer, bbox)

    with open("vyshhorod_full.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("\n[SUCCESS] saved to vyshhorod_full.json")
