"""
Vajra-OT — Compliance Mapping Engine (Task 57)

Maps vulnerability findings to three major OT security frameworks:
  1. IEC 62443  — Security Requirements (SR)
  2. NIST SP 800-82  — Security Controls
  3. MITRE ATT&CK for ICS  — Technique IDs

Input:  prioritized_findings[] from severity_tagger.py
Output: findings enriched with iec62443, nist_80082, and mitre_attack fields
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# IEC 62443 Mapping Tables
# ──────────────────────────────────────────────────────────────────────

IEC62443_MAPPING: Dict[str, List[Dict[str, str]]] = {
    "default_credentials": [
        {
            "requirement": "SR 1.5",
            "title": "Authenticator Management",
            "description": "All default, vendor-supplied credentials shall be changed before deployment.",
            "security_level": "SL-1",
        },
        {
            "requirement": "SR 1.1",
            "title": "Human User Identification and Authentication",
            "description": "The system shall identify and authenticate all human users.",
            "security_level": "SL-1",
        },
    ],
    "missing_authentication": [
        {
            "requirement": "SR 1.1",
            "title": "Human User Identification and Authentication",
            "description": "The system shall identify and authenticate all human users.",
            "security_level": "SL-1",
        },
        {
            "requirement": "SR 2.1",
            "title": "Authorization Enforcement",
            "description": "The system shall enforce assigned privileges for access to resources.",
            "security_level": "SL-2",
        },
    ],
    "cve_match": [
        {
            "requirement": "SR 1.13",
            "title": "Access via Untrusted Networks",
            "description": "Monitor and control access via untrusted networks to reduce attack surface.",
            "security_level": "SL-2",
        },
        {
            "requirement": "SR 3.4",
            "title": "Software and Information Integrity",
            "description": "Protect against unauthorized changes to software and information.",
            "security_level": "SL-2",
        },
    ],
    "insecure_protocol": [
        {
            "requirement": "SR 3.1",
            "title": "Communication Integrity",
            "description": "Protect the integrity of transmitted information.",
            "security_level": "SL-2",
        },
        {
            "requirement": "SR 4.1",
            "title": "Information Confidentiality",
            "description": "Protect the confidentiality of information at rest and in transit.",
            "security_level": "SL-3",
        },
    ],
    "outdated_firmware": [
        {
            "requirement": "SR 2.4",
            "title": "Mobile Code",
            "description": "Control and monitor the use of mobile code and software updates.",
            "security_level": "SL-2",
        },
        {
            "requirement": "SR 3.4",
            "title": "Software and Information Integrity",
            "description": "Protect against unauthorized changes to software.",
            "security_level": "SL-2",
        },
    ],
    "unsigned_firmware": [
        {
            "requirement": "SR 3.4",
            "title": "Software and Information Integrity",
            "description": "Protect against unauthorized changes to software; verify firmware signatures.",
            "security_level": "SL-3",
        },
    ],
    "keyswitch_bypass": [
        {
            "requirement": "SR 2.1",
            "title": "Authorization Enforcement",
            "description": "Enforce assigned privileges — physical key position shall restrict remote access.",
            "security_level": "SL-2",
        },
    ],
    "cleartext_management": [
        {
            "requirement": "SR 4.1",
            "title": "Information Confidentiality",
            "description": "Management channels must protect credential confidentiality in transit.",
            "security_level": "SL-2",
        },
    ],
    "dos_exhaustion": [
        {
            "requirement": "SR 7.1",
            "title": "Denial of Service Protection",
            "description": "The system shall protect against denial-of-service attacks.",
            "security_level": "SL-2",
        },
    ],
}


# ──────────────────────────────────────────────────────────────────────
# NIST SP 800-82 Mapping Tables
# ──────────────────────────────────────────────────────────────────────

NIST80082_MAPPING: Dict[str, List[Dict[str, str]]] = {
    "default_credentials": [
        {
            "control": "IA-5",
            "title": "Authenticator Management",
            "family": "Identification and Authentication",
            "description": "Manage system authenticators — prohibit factory-default credentials.",
        },
    ],
    "missing_authentication": [
        {
            "control": "AC-3",
            "title": "Access Enforcement",
            "family": "Access Control",
            "description": "Enforce approved authorizations for access to resources.",
        },
        {
            "control": "AC-17",
            "title": "Remote Access",
            "family": "Access Control",
            "description": "Establish usage restrictions and implementation guidance for remote access.",
        },
    ],
    "cve_match": [
        {
            "control": "RA-5",
            "title": "Vulnerability Scanning",
            "family": "Risk Assessment",
            "description": "Scan for vulnerabilities and remediate legitimate findings.",
        },
        {
            "control": "SI-2",
            "title": "Flaw Remediation",
            "family": "System and Information Integrity",
            "description": "Identify, report, and correct information system flaws.",
        },
    ],
    "insecure_protocol": [
        {
            "control": "SC-8",
            "title": "Transmission Confidentiality and Integrity",
            "family": "System and Communications Protection",
            "description": "Protect the confidentiality and integrity of transmitted information.",
        },
        {
            "control": "SC-7",
            "title": "Boundary Protection",
            "family": "System and Communications Protection",
            "description": "Monitor and control communications at external and key internal boundaries.",
        },
    ],
    "outdated_firmware": [
        {
            "control": "SI-2",
            "title": "Flaw Remediation",
            "family": "System and Information Integrity",
            "description": "Identify, report, and correct information system flaws in a timely manner.",
        },
    ],
    "unsigned_firmware": [
        {
            "control": "SI-7",
            "title": "Software, Firmware, and Information Integrity",
            "family": "System and Information Integrity",
            "description": "Employ integrity verification tools to detect unauthorized changes to software and firmware.",
        },
    ],
    "keyswitch_bypass": [
        {
            "control": "PE-3",
            "title": "Physical Access Control",
            "family": "Physical and Environmental Protection",
            "description": "Enforce physical access authorizations at entry/exit points.",
        },
    ],
    "cleartext_management": [
        {
            "control": "SC-8",
            "title": "Transmission Confidentiality and Integrity",
            "family": "System and Communications Protection",
            "description": "Protect the confidentiality of management sessions in transit.",
        },
        {
            "control": "IA-2",
            "title": "Identification and Authentication (Organizational Users)",
            "family": "Identification and Authentication",
            "description": "Uniquely identify and authenticate users over encrypted channels.",
        },
    ],
    "dos_exhaustion": [
        {
            "control": "SC-5",
            "title": "Denial of Service Protection",
            "family": "System and Communications Protection",
            "description": "Protect against or limit the effects of denial-of-service attacks.",
        },
    ],
}


# ──────────────────────────────────────────────────────────────────────
# MITRE ATT&CK for ICS Mapping Tables
# ──────────────────────────────────────────────────────────────────────

MITRE_ATTACK_ICS_MAPPING: Dict[str, List[Dict[str, str]]] = {
    "default_credentials": [
        {
            "technique_id": "T0812",
            "technique_name": "Default Credentials",
            "tactic": "Lateral Movement",
            "url": "https://attack.mitre.org/techniques/T0812/",
        },
        {
            "technique_id": "T0859",
            "technique_name": "Valid Accounts",
            "tactic": "Persistence",
            "url": "https://attack.mitre.org/techniques/T0859/",
        },
    ],
    "missing_authentication": [
        {
            "technique_id": "T0866",
            "technique_name": "Exploitation of Remote Services",
            "tactic": "Lateral Movement",
            "url": "https://attack.mitre.org/techniques/T0866/",
        },
        {
            "technique_id": "T0855",
            "technique_name": "Unauthorized Command Message",
            "tactic": "Impair Process Control",
            "url": "https://attack.mitre.org/techniques/T0855/",
        },
    ],
    "cve_match": [
        {
            "technique_id": "T0866",
            "technique_name": "Exploitation of Remote Services",
            "tactic": "Lateral Movement",
            "url": "https://attack.mitre.org/techniques/T0866/",
        },
    ],
    "insecure_protocol": [
        {
            "technique_id": "T0830",
            "technique_name": "Man in the Middle",
            "tactic": "Collection",
            "url": "https://attack.mitre.org/techniques/T0830/",
        },
        {
            "technique_id": "T0801",
            "technique_name": "Monitor Process State",
            "tactic": "Collection",
            "url": "https://attack.mitre.org/techniques/T0801/",
        },
    ],
    "outdated_firmware": [
        {
            "technique_id": "T0857",
            "technique_name": "System Firmware",
            "tactic": "Persistence",
            "url": "https://attack.mitre.org/techniques/T0857/",
        },
    ],
    "unsigned_firmware": [
        {
            "technique_id": "T0857",
            "technique_name": "System Firmware",
            "tactic": "Persistence",
            "url": "https://attack.mitre.org/techniques/T0857/",
        },
    ],
    "keyswitch_bypass": [
        {
            "technique_id": "T0858",
            "technique_name": "Change Operating Mode",
            "tactic": "Evasion",
            "url": "https://attack.mitre.org/techniques/T0858/",
        },
    ],
    "cleartext_management": [
        {
            "technique_id": "T0830",
            "technique_name": "Man in the Middle",
            "tactic": "Collection",
            "url": "https://attack.mitre.org/techniques/T0830/",
        },
    ],
    "dos_exhaustion": [
        {
            "technique_id": "T0814",
            "technique_name": "Denial of Service",
            "tactic": "Inhibit Response Function",
            "url": "https://attack.mitre.org/techniques/T0814/",
        },
    ],
}


# ──────────────────────────────────────────────────────────────────────
# Compliance Engine
# ──────────────────────────────────────────────────────────────────────

class ComplianceEngine:
    """
    Maps vulnerability findings to IEC 62443, NIST SP 800-82,
    and MITRE ATT&CK for ICS framework references.
    """

    def __init__(self):
        self.name = "Compliance Engine"
        logger.info(f"{self.name} initialized")

    def map_findings(self, findings: List[Dict]) -> List[Dict]:
        """
        Enrich each finding with compliance framework references.

        Args:
            findings: Prioritized findings from SeverityTagger/PrioritizationEngine

        Returns:
            Findings with iec62443, nist_80082, and mitre_attack fields added
        """
        mapped = []

        for finding in findings:
            finding_type = finding.get("finding_type", "")

            enriched = {
                **finding,
                "iec62443": IEC62443_MAPPING.get(finding_type, []),
                "nist_80082": NIST80082_MAPPING.get(finding_type, []),
                "mitre_attack_ics": MITRE_ATTACK_ICS_MAPPING.get(finding_type, []),
            }

            # Add compliance summary counts
            enriched["compliance_coverage"] = {
                "iec62443_count": len(enriched["iec62443"]),
                "nist_80082_count": len(enriched["nist_80082"]),
                "mitre_attack_count": len(enriched["mitre_attack_ics"]),
                "total_mappings": (
                    len(enriched["iec62443"])
                    + len(enriched["nist_80082"])
                    + len(enriched["mitre_attack_ics"])
                ),
            }

            mapped.append(enriched)
            logger.debug(
                "Mapped %s → %d IEC, %d NIST, %d MITRE refs",
                finding_type,
                len(enriched["iec62443"]),
                len(enriched["nist_80082"]),
                len(enriched["mitre_attack_ics"]),
            )

        logger.info("Compliance mapping complete: %d findings enriched", len(mapped))
        return mapped

    def get_compliance_summary(self, mapped_findings: List[Dict]) -> Dict:
        """
        Generate an aggregate compliance gap summary across all findings.

        Returns:
            Dict with violated requirements grouped by framework
        """
        iec_violations: Dict[str, Dict] = {}
        nist_violations: Dict[str, Dict] = {}
        mitre_techniques: Dict[str, Dict] = {}

        for finding in mapped_findings:
            severity = finding.get("severity", "Medium")

            for ref in finding.get("iec62443", []):
                key = ref["requirement"]
                if key not in iec_violations:
                    iec_violations[key] = {
                        **ref,
                        "finding_count": 0,
                        "max_severity": "Low",
                    }
                iec_violations[key]["finding_count"] += 1
                iec_violations[key]["max_severity"] = _higher_severity(
                    iec_violations[key]["max_severity"], severity
                )

            for ref in finding.get("nist_80082", []):
                key = ref["control"]
                if key not in nist_violations:
                    nist_violations[key] = {
                        **ref,
                        "finding_count": 0,
                        "max_severity": "Low",
                    }
                nist_violations[key]["finding_count"] += 1
                nist_violations[key]["max_severity"] = _higher_severity(
                    nist_violations[key]["max_severity"], severity
                )

            for ref in finding.get("mitre_attack_ics", []):
                key = ref["technique_id"]
                if key not in mitre_techniques:
                    mitre_techniques[key] = {
                        **ref,
                        "finding_count": 0,
                        "max_severity": "Low",
                    }
                mitre_techniques[key]["finding_count"] += 1
                mitre_techniques[key]["max_severity"] = _higher_severity(
                    mitre_techniques[key]["max_severity"], severity
                )

        return {
            "iec62443_gaps": sorted(
                iec_violations.values(),
                key=lambda x: _severity_rank(x["max_severity"]),
                reverse=True,
            ),
            "nist_80082_gaps": sorted(
                nist_violations.values(),
                key=lambda x: _severity_rank(x["max_severity"]),
                reverse=True,
            ),
            "mitre_attack_techniques": sorted(
                mitre_techniques.values(),
                key=lambda x: _severity_rank(x["max_severity"]),
                reverse=True,
            ),
            "totals": {
                "iec62443_violated": len(iec_violations),
                "nist_80082_violated": len(nist_violations),
                "mitre_techniques_observed": len(mitre_techniques),
            },
        }


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────

_SEVERITY_ORDER = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}


def _severity_rank(severity: str) -> int:
    return _SEVERITY_ORDER.get(severity, 0)


def _higher_severity(a: str, b: str) -> str:
    return a if _severity_rank(a) >= _severity_rank(b) else b
