"""
Agent 11: Recommendation Agent
Generates plain-language, prioritized remediation recommendations.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class RecommendationAgent:
    """
    Generates actionable, prioritized remediation recommendations.
    
    Future extension points:
    - LLM-powered recommendation synthesis
    - Patch planning with maintenance window scheduling
    - Incident response playbook generation
    - Compliance-driven remediation roadmaps
    """
    
    # Detailed remediation templates
    REMEDIATION_TEMPLATES = {
        "default_credentials": {
            "action": "Change Default Credentials",
            "steps": [
                "Identify all devices using default credentials",
                "Generate strong, unique passwords (minimum 12 characters, mixed case, numbers, symbols)",
                "Update credentials through vendor management interface",
                "Document new credentials in secure password vault",
                "Verify authentication with new credentials"
            ],
            "tools_needed": ["Password manager", "Vendor configuration tool"],
            "downtime_required": False,
            "safety_considerations": "Can be performed during normal operation"
        },
        "missing_authentication": {
            "action": "Implement Authentication Controls",
            "steps": [
                "Configure firewall rules to restrict Modbus/TCP write access",
                "Create whitelist of authorized IP addresses",
                "Enable protocol-specific authentication if available",
                "Test write operations from authorized and unauthorized sources",
                "Monitor for unauthorized write attempts"
            ],
            "tools_needed": ["Firewall/ACL configuration", "Network monitoring"],
            "downtime_required": False,
            "safety_considerations": "Test carefully to avoid blocking legitimate control operations"
        },
        "unsigned_firmware": {
            "action": "Enforce Signed Firmware Policy",
            "steps": [
                "Verify if firmware write-protection toggle/switch is physically enabled on the device",
                "Apply password protection to programming/engineering ports",
                "Request signed firmware path upgrade options from the vendor",
                "Deploy network firewall access lists to block unauthorized downloads to the controller"
            ],
            "tools_needed": ["Engineering software", "Industrial firewall"],
            "downtime_required": False,
            "safety_considerations": "Coordinate security policy parameters with vendor support."
        },
        "keyswitch_bypass": {
            "action": "Lock Key Switch in RUN Mode",
            "steps": [
                "Physically inspect the PLC keyswitch state and set it to 'RUN'",
                "Remove physical key to prevent operational tamper",
                "Configure controller security password to restrict remote STOP/START command execution",
                "Audit logic changes periodically via program checksum verify checks"
            ],
            "tools_needed": ["Physical key access", "PLC Programming Suite"],
            "downtime_required": False,
            "safety_considerations": "Keep in RUN mode during operations; switch to TERM only during authorized maintenance windows."
        },
        "cleartext_management": {
            "action": "Disable Cleartext Legacy Ports",
            "steps": [
                "Access device system configuration console",
                "Deactivate Telnet (port 23) and FTP (port 21) listeners",
                "Enable secure cryptographic SSH (port 22) or HTTPS (port 443) services instead",
                "Update engineering documentation to specify secure SSH console connection"
            ],
            "tools_needed": ["Device management console", "SSH certificate keygen"],
            "downtime_required": False,
            "safety_considerations": "Confirm all engineering terminals have secure SSH clients installed before disabling Telnet."
        },
        "dos_exhaustion": {
            "action": "Configure Rate Limiting & TCP Keepalives",
            "steps": [
                "Configure local switch/firewall to limit concurrent TCP sessions on port 502/5020",
                "Enable TCP Keep-Alive parameters on the PLC CPU configuration settings",
                "Configure short idle connection timeout threshold to prune stale sockets",
                "Deploy intrusion detection signatures for SYN flood patterns"
            ],
            "tools_needed": ["Network switch/firewall manager", "PLC parameter settings"],
            "downtime_required": False,
            "safety_considerations": "Adjust timeouts carefully to ensure SCADA polling cycles remain uninterrupted."
        },
        "cve_match": {
            "action": "Apply Security Patch or Firmware Upgrade",
            "steps": [
                "Review vendor security advisory and patch notes",
                "Test patch in non-production environment or digital twin",
                "Schedule maintenance window with operations team",
                "Back up current configuration and firmware",
                "Apply patch/upgrade during scheduled window",
                "Verify system functionality post-upgrade",
                "Monitor for issues in first 24-48 hours"
            ],
            "tools_needed": ["Vendor firmware/patch", "Configuration backup tool", "Test environment"],
            "downtime_required": True,
            "safety_considerations": "Coordinate with operations, ensure backup systems are active"
        },
        "insecure_protocol": {
            "action": "Mitigate Insecure Protocol Usage",
            "steps": [
                "Implement network segmentation to isolate OT protocols",
                "Deploy IDS/IPS to monitor protocol traffic",
                "Consider VPN or encrypted tunnel for remote access",
                "Evaluate migration to secure protocol variants (long-term)",
                "Document protocol usage and security controls"
            ],
            "tools_needed": ["Network segmentation", "IDS/IPS", "VPN"],
            "downtime_required": False,
            "safety_considerations": "Network changes must be tested to avoid control disruption"
        },
        "open_unused_ports": {
            "action": "Close Unused Network Ports",
            "steps": [
                "Review current open ports against required services",
                "Identify non-essential services (e.g., FTP, Telnet) running on the device",
                "Disable unused services via device configuration",
                "Verify normal operations are unaffected",
                "Update baseline configuration documentation"
            ],
            "tools_needed": ["Port scanner", "Device configuration manual"],
            "downtime_required": False,
            "safety_considerations": "Ensure port closure does not disrupt legitimate OT communication"
        },
        "unrestricted_remote_access": {
            "action": "Secure Remote Access",
            "steps": [
                "Identify all remote access points (e.g., RDP, VNC, SSH) to the OT environment",
                "Implement Multi-Factor Authentication (MFA) for all remote sessions",
                "Restrict remote access to jump servers or jump hosts within a DMZ",
                "Configure session timeouts and audit logging",
                "Review access logs for unauthorized attempts"
            ],
            "tools_needed": ["VPN/Jump Server", "MFA Solution", "Firewall"],
            "downtime_required": False,
            "safety_considerations": "Coordinate with remote engineers to avoid locking them out during emergencies"
        }
    }
    
    def __init__(self):
        self.name = "Recommendation Agent"
        logger.info(f"{self.name} initialized")
    
    def generate_recommendations(
        self,
        prioritized_findings: List[Dict],
        assets_map: Dict[str, Dict]
    ) -> List[Dict]:
        """
        Generate plain-language recommendations for each finding.
        
        Args:
            prioritized_findings: Findings sorted by priority
            assets_map: Map of asset_id to asset details
        
        Returns:
            List of recommendations with action plans
        """
        recommendations = []
        
        for finding in prioritized_findings:
            asset_id = finding.get("asset_id")
            asset = assets_map.get(asset_id, {})
            
            recommendation = self._generate_recommendation(finding, asset)
            recommendations.append(recommendation)
        
        logger.info(f"Generated {len(recommendations)} recommendations")
        return recommendations
    
    def _generate_recommendation(self, finding: Dict, asset: Dict) -> Dict:
        """Generate a single recommendation."""
        finding_type = finding.get("finding_type")
        severity = finding.get("severity")
        priority_rank = finding.get("priority_rank")
        
        # Get template
        is_generic = False
        template = self.REMEDIATION_TEMPLATES.get(finding_type)
        if not template:
            template = self._get_generic_template()
            is_generic = True
        
        # Generate context-aware description
        description = self._generate_description(finding, asset, template)
        
        if is_generic:
            description = (
                f"⚠️ Notice: The misconfiguration '{finding_type}' is out of style "
                "(no specific template found). Applying universal remediation guidelines.\n\n"
                f"{description}"
            )
        
        # Generate urgency message
        urgency = self._generate_urgency(finding, asset)
        
        return {
            "finding_id": finding.get("asset_id") + "_" + finding_type,
            "priority_rank": priority_rank,
            "severity": severity,
            "title": finding.get("title"),
            "asset_id": finding.get("asset_id"),
            "asset_name": asset.get("hostname", asset.get("id")),
            "asset_role": asset.get("functional_role"),
            "asset_criticality": asset.get("criticality"),
            "action": template["action"],
            "description": description,
            "urgency": urgency,
            "steps": template["steps"],
            "tools_needed": template["tools_needed"],
            "estimated_hours": finding.get("estimated_fix_hours"),
            "downtime_required": template["downtime_required"],
            "safety_considerations": template["safety_considerations"],
            "risk_reduction": finding.get("risk_reduction_impact")
        }
    
    def _generate_description(self, finding: Dict, asset: Dict, template: Dict) -> str:
        """Generate context-aware description."""
        asset_name = asset.get("hostname", asset.get("id"))
        role = asset.get("functional_role", "Unknown")
        criticality = asset.get("criticality", "Medium")
        
        base_desc = finding.get("description", "")
        
        context = (
            f"{asset_name} ({role}, {criticality} criticality) has a "
            f"{finding.get('severity')} severity vulnerability: {base_desc}"
        )
        
        return context
    
    def _generate_urgency(self, finding: Dict, asset: Dict) -> str:
        """Generate urgency message."""
        severity = finding.get("severity")
        criticality = asset.get("criticality", "Medium")
        role = asset.get("functional_role", "Unknown")
        
        if severity == "Critical" and criticality == "Critical":
            return (
                f"🚨 URGENT: {role} is safety-critical. "
                f"Address immediately - this poses a severe operational risk."
            )
        elif severity == "Critical":
            return "⚠️ HIGH PRIORITY: Address within 24-48 hours. Significant security risk."
        elif severity == "High":
            return "⚠️ MEDIUM PRIORITY: Address within 1 week. Notable security gap."
        else:
            return "📋 STANDARD PRIORITY: Address during next maintenance window."
    
    def _get_generic_template(self) -> Dict:
        """Generic template for unknown finding types."""
        return {
            "action": "Remediate Security Finding",
            "steps": [
                "Review finding details and vendor documentation",
                "Assess impact on operations",
                "Develop remediation plan",
                "Test in non-production environment",
                "Apply fix during maintenance window",
                "Verify resolution"
            ],
            "tools_needed": ["Vendor documentation", "Test environment"],
            "downtime_required": True,
            "safety_considerations": "Coordinate with operations team"
        }
    
    def format_executive_summary(
        self,
        recommendations: List[Dict],
        total_assets: int
    ) -> str:
        """
        Generate plain-language executive summary.
        
        Future: This would use an LLM for natural language generation.
        """
        if not recommendations:
            return "✅ No critical vulnerabilities detected. All systems appear secure."
        
        critical_count = sum(1 for r in recommendations if r["severity"] == "Critical")
        high_count = sum(1 for r in recommendations if r["severity"] == "High")
        
        summary = f"""
## Executive Summary

Scanned {total_assets} OT assets and identified {len(recommendations)} security findings.

**Risk Overview:**
- 🚨 {critical_count} Critical findings requiring immediate action
- ⚠️ {high_count} High priority findings
- 📋 {len(recommendations) - critical_count - high_count} Medium/Low priority items

**Top 3 Priorities:**
"""
        
        for i, rec in enumerate(recommendations[:3], 1):
            summary += f"\n{i}. {rec['urgency']}\n"
            summary += f"   {rec['asset_name']}: {rec['title']}\n"
            summary += f"   Fix time: ~{rec['estimated_hours']} hours\n"
        
        return summary
