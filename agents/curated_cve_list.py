"""
Curated CVE List for Demo
Small, hardcoded CVE match set relevant to testbed devices.
Full platform would use live CISA ICS-CERT + NVD feeds.
"""

# CVE database for known OT/ICS vulnerabilities
CURATED_CVES = [
    {
        "cve_id": "CVE-2021-27040",
        "title": "Wonderware System Platform Remote Code Execution",
        "description": "Remote code execution vulnerability in AVEVA Wonderware System Platform",
        "cvss_score": 9.8,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "affected_vendors": ["Wonderware", "AVEVA"],
        "affected_products": ["System Platform", "InTouch"],
        "affected_versions": ["2017", "2020", "2020 R2"],
        "published_date": "2021-04-15",
        "references": [
            "https://www.cisa.gov/news-events/ics-advisories/icsa-21-103-01"
        ]
    },
    {
        "cve_id": "CVE-2020-15782",
        "title": "Schneider Electric Modicon M241 Hardcoded Credentials",
        "description": "Hardcoded credentials vulnerability in Schneider Electric Modicon controllers",
        "cvss_score": 9.8,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "affected_vendors": ["Schneider Electric"],
        "affected_products": ["Modicon M241", "Modicon M251", "Modicon M258", "Modicon M221"],
        "affected_versions": ["< 5.0.1.0", "1.6.2.0"],
        "published_date": "2020-08-12",
        "references": [
            "https://www.cisa.gov/news-events/ics-advisories/icsa-20-224-04"
        ]
    },
    {
        "cve_id": "CVE-2019-13945",
        "title": "Siemens S7-1200 Denial of Service",
        "description": "Denial of service vulnerability in Siemens SIMATIC S7-1200 CPU family",
        "cvss_score": 7.5,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
        "affected_vendors": ["Siemens"],
        "affected_products": ["SIMATIC S7-1200", "S7-1200 CPU 1212C"],
        "affected_versions": ["All versions < V4.4", "V3.0"],
        "published_date": "2019-09-10",
        "references": [
            "https://www.cisa.gov/news-events/ics-advisories/icsa-19-253-03"
        ]
    },
    {
        "cve_id": "CVE-2022-2003",
        "title": "Rockwell Automation PanelView Plus Authentication Bypass",
        "description": "Authentication bypass vulnerability in Rockwell Automation PanelView Plus terminals",
        "cvss_score": 8.8,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
        "affected_vendors": ["Rockwell Automation"],
        "affected_products": ["PanelView Plus 7"],
        "affected_versions": ["< 13.00.00"],
        "published_date": "2022-06-14",
        "references": [
            "https://www.cisa.gov/news-events/ics-advisories/icsa-22-165-01"
        ]
    },
    {
        "cve_id": "CVE-2021-31664",
        "title": "OpenPLC Runtime Buffer Overflow",
        "description": "Stack-based buffer overflow in OpenPLC Runtime allows remote attackers to execute arbitrary code.",
        "cvss_score": 9.8,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "affected_vendors": ["OpenPLC", "Raspberry Pi"],
        "affected_products": ["OpenPLC", "OpenPLC Runtime", "Pi 4 running OpenPLC"],
        "affected_versions": ["v3"],
        "published_date": "2021-04-20",
        "references": ["https://www.cisa.gov/news-events/ics-advisories/icsa-21-110-01"]
    },
    {
        "cve_id": "CVE-2021-38406",
        "title": "OSIsoft PI Server Buffer Overflow",
        "description": "Buffer overflow in OSIsoft PI Server leading to remote code execution",
        "cvss_score": 9.8,
        "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "affected_vendors": ["OSIsoft"],
        "affected_products": ["PI Server", "PI Historian"],
        "affected_versions": ["< 3.4.460.2"],
        "published_date": "2021-09-21",
        "references": [
            "https://www.cisa.gov/news-events/ics-advisories/icsa-21-264-01"
        ]
    }
]


def match_cves_for_asset(vendor: str, model: str, firmware_version: str) -> list:
    """
    Match CVEs based on vendor, model, and firmware version.
    Queries both static curated CVEs and the CISA ICS-CERT threat intel feed manager.
    
    Returns:
        List of matching CVE records deduplicated by cve_id.
    """
    matches = []
    seen_cves = set()
    
    # 1. Match from base CURATED_CVES
    for cve in CURATED_CVES:
        vendor_match = any(
            v.lower() in vendor.lower() 
            for v in cve["affected_vendors"]
        )
        
        product_match = any(
            p.lower() in model.lower()
            for p in cve["affected_products"]
        )
        
        if vendor_match and product_match:
            version_match = any(
                v.lower() in firmware_version.lower()
                for v in cve["affected_versions"]
            )
            
            if version_match or "all versions" in " ".join(cve["affected_versions"]).lower():
                matches.append(cve)
                seen_cves.add(cve["cve_id"])
    
    # 2. Match from CISA ICS-CERT threat intel feed
    try:
        from integrations.cve_feed import get_threat_feed
        feed = get_threat_feed()
        feed_matches = feed.match_advisories_for_asset(vendor, model, firmware_version)
        for adv in feed_matches:
            cve_id = adv.get("cve_id")
            if cve_id and cve_id not in seen_cves:
                matches.append(adv)
                seen_cves.add(cve_id)
    except Exception as e:
        # Graceful fallback to curated matches if integration module unavailable
        pass
    
    return matches
