import { useState } from "react";

interface Finding {
  id: string;
  title: string;
  mitreTactic: string;
  confidence: number;
  severity: "Critical" | "High" | "Medium" | "Low";
  evidence: string[];
}

const mockFindings: Finding[] = [
  {
    id: "1",
    title: "Unconstrained Delegation on Critical Service Account",
    mitreTactic: "T1558.003",
    confidence: 94,
    severity: "Critical",
    evidence: [
      "Service account SVC_DB_PROD has TRUSTED_FOR_DELEGATION flag",
      "Account has SPN registered for MSSQL service",
      "No selective authentication constraints configured"
    ]
  },
  {
    id: "2",
    title: "Generic All Rights Path to Domain Admin",
    mitreTactic: "T1078.002",
    confidence: 87,
    severity: "Critical",
    evidence: [
      "User JSMITH has GenericAll on group IT_ADMINS",
      "IT_ADMINS nested in DOMAIN_ADMINS",
      "2-hop path detected via group membership"
    ]
  },
  {
    id: "3",
    title: "DCSync Rights on Standard User Account",
    mitreTactic: "T1003.006",
    confidence: 91,
    severity: "High",
    evidence: [
      "User BACKUP_OPERATOR has DS-Replication-Get-Changes",
      "Account active, last logon 2 days ago",
      "No MFA enrolled on account"
    ]
  },
  {
    id: "4",
    title: "Weak Kerberos Encryption on Computer Object",
    mitreTactic: "T1558.003",
    confidence: 76,
    severity: "Medium",
    evidence: [
      "Computer WKS-042 supports RC4_HMAC only",
      "AES encryption not configured",
      "Legacy protocol enabled"
    ]
  }
];

const severityColors = {
  Critical: "#C0392B",
  High: "#E07B39",
  Medium: "#C9A84C",
  Low: "#4A7C59"
};

export function FindingsList({ onFindingSelect }: { onFindingSelect: (finding: Finding) => void }) {
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [sortOrder, setSortOrder] = useState<"Risk Score ↓" | "Risk Score ↑">("Risk Score ↓");

  return (
    <div className="w-[280px] h-full border-r border-[#1F1F1F] bg-[#141414] flex flex-col">
      <div className="px-3 py-3 border-b border-[#1F1F1F]">
        <div
          className="text-[11px] tracking-[0.1em] mb-2"
          style={{ fontFamily: "IBM Plex Mono", color: "#6B6B6B" }}
        >
          FINDINGS
        </div>
        <select
          value={sortOrder}
          onChange={(e) => setSortOrder(e.target.value as typeof sortOrder)}
          className="bg-transparent text-[#E8E8E8] text-[13px] border-none outline-none cursor-pointer"
          style={{ fontFamily: "Inter" }}
        >
          <option value="Risk Score ↓">Risk Score ↓</option>
          <option value="Risk Score ↑">Risk Score ↑</option>
        </select>
      </div>

      <div className="flex-1 overflow-y-auto">
        {mockFindings.map((finding) => (
          <div
            key={finding.id}
            className="border-l-[1px] cursor-pointer hover:bg-[#1F1F1F] transition-colors"
            style={{ borderLeftColor: severityColors[finding.severity] }}
            onClick={() => {
              setExpandedId(expandedId === finding.id ? null : finding.id);
              onFindingSelect(finding);
            }}
          >
            <div className="py-2 px-3">
              <div className="flex items-start justify-between mb-1">
                <div
                  className="text-[13px] pr-2 flex-1"
                  style={{ fontFamily: "Inter", color: "#E8E8E8" }}
                >
                  {finding.title}
                </div>
                <div
                  className="text-[11px] whitespace-nowrap"
                  style={{ fontFamily: "JetBrains Mono", color: "#E8E8E8" }}
                >
                  {finding.confidence}%
                </div>
              </div>
              <div className="flex items-center justify-between">
                <div
                  className="text-[11px]"
                  style={{ fontFamily: "JetBrains Mono", color: "#6B6B6B" }}
                >
                  {finding.mitreTactic}
                </div>
                <div
                  className="text-[10px] uppercase tracking-wide"
                  style={{
                    fontFamily: "IBM Plex Mono",
                    color: severityColors[finding.severity]
                  }}
                >
                  {finding.severity}
                </div>
              </div>
            </div>

            {expandedId === finding.id && (
              <div
                className="px-3 py-2 bg-[#0D0D0D] text-[11px]"
                style={{ fontFamily: "JetBrains Mono", color: "#6B6B6B" }}
              >
                {finding.evidence.map((item, idx) => (
                  <div key={idx} className="mb-1">
                    • {item}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
