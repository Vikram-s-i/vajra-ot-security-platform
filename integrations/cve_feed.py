"""
Vajra-OT — CISA ICS-CERT & Threat Intelligence Feed Integration (Task 26).

Ingests CISA ICS-CERT advisories and NVD feeds filtered to on-site industrial
vendors (Siemens, Schneider, OpenPLC, Rockwell, Moxa, etc.) and OT protocols.
Provides offline-first fallback to local cache (data/cisa_ics_cache.json) for
air-gapped industrial plant operation.
"""

import os
import json
import logging
import urllib.request
import urllib.error
from typing import List, Dict, Optional, Any
from datetime import datetime

logger = logging.getLogger("VajraThreatFeed")

# Default industrial vendors monitored on-site
SUPPORTED_VENDORS = [
    "siemens",
    "schneider electric",
    "schneider",
    "openplc",
    "rockwell automation",
    "allen-bradley",
    "aveva",
    "wonderware",
    "osisoft",
    "moxa",
    "phoenix contact",
    "honeywell",
    "yokogawa",
    "abb",
    "wago",
]

# Standard CISA ICS advisory endpoint
CISA_ICS_ADVISORY_FEED_URL = "https://www.cisa.gov/sites/default/files/feeds/ics-advisories.json"


class ThreatFeedManager:
    """
    Manages CISA ICS-CERT and NVD threat intelligence feeds.
    Provides offline-first caching, live synchronization, and asset matching.
    """

    def __init__(self, cache_file_path: Optional[str] = None):
        if cache_file_path:
            self.cache_file = cache_file_path
        else:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.cache_file = os.path.join(project_root, "data", "cisa_ics_cache.json")

        self.advisories: List[Dict[str, Any]] = []
        self.last_sync_time: Optional[str] = None
        self.feed_source: str = "offline_cache"
        self.load_cache()

    def load_cache(self) -> int:
        """Loads cached CISA ICS-CERT advisories from disk."""
        if not os.path.exists(self.cache_file):
            logger.warning(f"Cache file {self.cache_file} not found. Initializing empty feed.")
            self.advisories = []
            return 0

        try:
            with open(self.cache_file, "r", encoding="utf-8") as f:
                self.advisories = json.load(f)
            self.feed_source = "offline_cache"
            logger.info(f"Loaded {len(self.advisories)} advisories from cache {self.cache_file}")
            return len(self.advisories)
        except Exception as e:
            logger.error(f"Failed to load threat feed cache from {self.cache_file}: {e}")
            self.advisories = []
            return 0

    def save_cache(self) -> bool:
        """Saves current advisories to local disk cache."""
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self.advisories, f, indent=2)
            logger.info(f"Saved {len(self.advisories)} advisories to {self.cache_file}")
            return True
        except Exception as e:
            logger.error(f"Failed to save threat feed cache: {e}")
            return False

    def sync_live_feed(self, timeout_sec: float = 3.0) -> Dict[str, Any]:
        """
        Attempts to fetch live CISA ICS advisories over HTTPS.
        If network fails, times out, or host is air-gapped, falls back gracefully to cache.
        """
        logger.info(f"Attempting live threat intel sync from {CISA_ICS_ADVISORY_FEED_URL}...")
        try:
            req = urllib.request.Request(
                CISA_ICS_ADVISORY_FEED_URL,
                headers={"User-Agent": "Vajra-OT-Threat-Sync/1.0", "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                if resp.status == 200:
                    raw_data = resp.read().decode("utf-8")
                    parsed_feed = json.loads(raw_data)
                    new_count = self._merge_live_feed(parsed_feed)
                    self.last_sync_time = datetime.now().isoformat()
                    self.feed_source = "live_cisa_feed"
                    self.save_cache()
                    return {
                        "status": "success",
                        "source": "live_cisa_feed",
                        "total_advisories": len(self.advisories),
                        "newly_added": new_count,
                        "timestamp": self.last_sync_time
                    }
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, Exception) as e:
            logger.warning(f"Live threat feed sync unavailable ({type(e).__name__}): {e}. Using offline cache.")
            self.feed_source = "offline_cache"
            return {
                "status": "fallback_to_cache",
                "source": "offline_cache",
                "total_advisories": len(self.advisories),
                "reason": str(e),
                "timestamp": datetime.now().isoformat()
            }

    def _merge_live_feed(self, raw_feed: Any) -> int:
        """Merges incoming live feed entries, filtering to on-site vendors and deduplicating by CVE ID."""
        existing_cves = {adv.get("cve_id") for adv in self.advisories if "cve_id" in adv}
        added_count = 0

        entries = raw_feed if isinstance(raw_feed, list) else raw_feed.get("advisories", [])
        for entry in entries:
            cve_id = entry.get("cve_id") or entry.get("id")
            if not cve_id or cve_id in existing_cves:
                continue

            # Check if vendor matches monitored OT inventory
            vendors = [v.lower() for v in entry.get("affected_vendors", [])]
            if not any(sv in " ".join(vendors) for sv in SUPPORTED_VENDORS):
                continue

            normalized_entry = {
                "cve_id": cve_id,
                "advisory_id": entry.get("advisory_id", ""),
                "title": entry.get("title", ""),
                "description": entry.get("description", ""),
                "cvss_score": float(entry.get("cvss_score", 7.5)),
                "cvss_vector": entry.get("cvss_vector", "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"),
                "affected_vendors": entry.get("affected_vendors", []),
                "affected_products": entry.get("affected_products", []),
                "affected_versions": entry.get("affected_versions", ["All versions"]),
                "published_date": entry.get("published_date", datetime.now().strftime("%Y-%m-%d")),
                "references": entry.get("references", [f"https://www.cisa.gov/search?q={cve_id}"]),
                "source": "cisa_ics_live"
            }
            self.advisories.append(normalized_entry)
            existing_cves.add(cve_id)
            added_count += 1

        return added_count

    def match_advisories_for_asset(self, vendor: str, model: str, firmware_version: str) -> List[Dict[str, Any]]:
        """
        Matches CISA advisories against asset vendor, model, and firmware version.
        Supports fuzzy keyword matching and version containment.
        """
        if not vendor or vendor.lower() in ("unknown", "generic"):
            return []

        vendor_lower = vendor.lower()
        model_lower = (model or "").lower()
        firmware_lower = (firmware_version or "").lower()

        matches = []
        for adv in self.advisories:
            # Check vendor match
            affected_vendors = [v.lower() for v in adv.get("affected_vendors", [])]
            vendor_match = any(
                v in vendor_lower or vendor_lower in v 
                for v in affected_vendors
            )
            if not vendor_match:
                continue

            # Check product match (if model is known)
            affected_products = [p.lower() for p in adv.get("affected_products", [])]
            product_match = False
            if not model_lower or model_lower in ("unknown", "generic plc", "generic controller"):
                product_match = True
            else:
                product_match = any(
                    p in model_lower or model_lower in p
                    for p in affected_products
                )

            if not product_match:
                continue

            # Check version match
            affected_versions = [v.lower() for v in adv.get("affected_versions", [])]
            version_match = (
                any(v in firmware_lower for v in affected_versions)
                or "all versions" in " ".join(affected_versions)
                or not firmware_lower
                or firmware_lower == "unknown"
            )

            if version_match:
                matches.append(adv)

        return matches

    def get_feed_statistics(self) -> Dict[str, Any]:
        """Returns diagnostic statistics about the loaded threat feed."""
        unique_vendors = set()
        for adv in self.advisories:
            for v in adv.get("affected_vendors", []):
                unique_vendors.add(v)

        return {
            "total_advisories": len(self.advisories),
            "source": self.feed_source,
            "monitored_vendors_count": len(unique_vendors),
            "vendors": sorted(list(unique_vendors)),
            "last_sync": self.last_sync_time or "using_cached_bundle"
        }


# Singleton instance for platform-wide reuse
_global_threat_feed: Optional[ThreatFeedManager] = None


def get_threat_feed() -> ThreatFeedManager:
    """Returns the singleton ThreatFeedManager instance."""
    global _global_threat_feed
    if _global_threat_feed is None:
        _global_threat_feed = ThreatFeedManager()
    return _global_threat_feed
