"""Download published reports into knowledge/external/ for the assistant.

Run once from the repo root:  python scripts/fetch_documents.py
The PDFs are not committed to Git. Check each publisher's terms, open every file to
confirm it downloaded correctly, and restart the API afterwards.
"""
from pathlib import Path

import httpx

SOURCES = {
    "nacto_shared_micromobility_2022.pdf":
        "https://nacto.org/wp-content/uploads/NACTO_sharedmicromobilitysnapshot_correctedNov3-2023-1.pdf",
    "nacto_shared_micromobility_2023.pdf":
        "https://nacto.org/wp-content/uploads/Shared-micro-in-2023-snapshot_FINAL_July22-2024.pdf",
    "usdot_shared_micromobility.pdf":
        "https://www.transportation.gov/sites/dot.gov/files/2025-01/Shared%20Micromobility%20%26%20Microtransit.pdf",
    "weather_and_bike_sharing_13_cities.pdf":
        "https://roderic.uv.es/bitstreams/0272a70b-62ad-45c5-9de9-b562de983262/download",
}

out = Path("knowledge/external")
out.mkdir(parents=True, exist_ok=True)
for name, url in SOURCES.items():
    try:
        r = httpx.get(url, follow_redirects=True, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise ValueError("response is not a PDF")
        (out / name).write_bytes(r.content)
        print(f"ok      {name} ({len(r.content) // 1024} KB)")
    except Exception as exc:
        print(f"FAILED  {name}: {exc}\n        download it in a browser: {url}")
