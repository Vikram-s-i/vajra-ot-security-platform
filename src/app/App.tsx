import { useState, useRef, useEffect, createContext, useContext, useCallback } from "react";
import { motion, AnimatePresence } from "motion/react";
import vajraLogo from "@/imports/WhatsApp_Image_2026-07-07_at_6.29.03_PM.jpeg";
import {
  Shield, AlertTriangle, Settings, HelpCircle,
  Moon, Sun, Send, Copy, RefreshCw, Cpu, Network,
  Server, Clock, Lock, Menu, Layers, Check,
  Wifi, Activity, ArrowRight, ChevronRight,
  X, Download, ExternalLink, Eye, Award,
  ChevronDown, Database, Terminal, Share2,
  Search, ThumbsUp, ThumbsDown, ShieldAlert,
  Zap, Plus, Pin, MessageSquare, Edit2, Trash2,
  Gauge, Wifi as WifiIcon, FlaskConical, AlertOctagon, Square, Bell, BellOff,
} from "lucide-react";

// ─── Types ────────────────────────────────────────────────────────────────────

type Page = "chat" | "topology" | "vulndb" | "dashboard";
type ResponseType = "text" | "discovery" | "assets" | "protocols" | "vulnerabilities" | "recommendations";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  responseType?: ResponseType;
  timestamp: Date;
  isNew?: boolean;
}

interface RightPanelItem {
  type: "device" | "vuln" | "asset" | "protocol";
  data: Record<string, any>;
}

const RPCtx = createContext<((item: RightPanelItem) => void) | null>(null);

// ─── Sidebar Navigation Data ──────────────────────────────────────────────────

const NAV_ITEMS: { id: string; label: string; icon: React.ElementType; page: Page }[] = [
  { id: "chat",     label: "Threat Assessment Chat", icon: Terminal, page: "chat"     },
  { id: "topology", label: "Asset Topology",          icon: Share2,   page: "topology" },
  { id: "vulndb",   label: "Vulnerability Database",  icon: Database, page: "vulndb"  },
];

const TARGET_ENV = {
  name: "Live OT Testbed (5 Assets)",
  fields: [
    { key: "Network",    value: "127.0.0.1 (vajra-ot)" },
    { key: "PLC-01",     value: "502 / 8443 (Conveyor)" },
    { key: "PLC-02",     value: "5022 / 8444 (Packaging)" },
    { key: "PLC-03",     value: "5023 / 8445 (Assembly)" },
    { key: "PLC-04",     value: "5024 / 8446 (Safety Sim)" },
    { key: "PLC-05",     value: "5025 / 10205 (Conpot)" },
  ],
};

// ─── Conversation History ─────────────────────────────────────────────────────

interface ConvItem { id: string; title: string; time: string; pinned?: boolean; }

// No static placeholder conversations — the sidebar is populated only by real user sessions

// ─── Suggestion Prompts ───────────────────────────────────────────────────────

const SUGGESTION_PROMPTS = [
  { icon: Search,        label: "Discover ICS/SCADA assets",   type: "discovery"       as ResponseType, query: "Discover all ICS/SCADA assets on the network" },
  { icon: AlertTriangle, label: "Assess OT vulnerabilities",    type: "vulnerabilities" as ResponseType, query: "Perform a full vulnerability assessment on all OT assets" },
  { icon: Wifi,          label: "Identify active protocols",    type: "protocols"       as ResponseType, query: "Identify all active industrial protocols in use" },
  { icon: Zap,           label: "Generate remediation plan",    type: "recommendations" as ResponseType, query: "Generate a prioritised remediation plan for OT infrastructure" },
  { icon: Cpu,           label: "Profile industrial assets",    type: "assets"          as ResponseType, query: "Identify and classify all industrial assets on the network" },
  { icon: Network,       label: "Show network topology",        type: "discovery"       as ResponseType, query: "Show the complete OT network topology and zone segmentation" },
];

// ─── Response Text ────────────────────────────────────────────────────────────

const RESPONSE_TEXT: Record<ResponseType, string> = {
  text:            "How can I assist with your OT security assessment today?",
  discovery:       "OT network scan complete.\n\nI discovered **47 devices** across **3 VLANs** and flagged **12 high-risk assets** requiring immediate attention.\n\nClick any device row to open the full detail panel.",
  assets:          "Asset identification complete.\n\nI profiled **47 industrial assets** categorised by function, criticality, and network zone.\n\nClick any card to view the complete profile.",
  protocols:       "Protocol analysis complete.\n\nI detected **8 industrial protocols** actively in use. Several present critical security gaps.\n\nClick any row for the full security breakdown.",
  vulnerabilities: "Vulnerability scan complete.\n\n**30 security findings** identified — **3 critical** requiring immediate remediation.\n\nClick any finding to view CVE details, evidence, and mitigation steps.",
  recommendations: "Threat analysis complete.\n\n**4 prioritised remediation actions** ranked by risk-reduction impact. Expand any item for step-by-step implementation guidance.",
};

// ─── Domain Data ──────────────────────────────────────────────────────────────

const DISCOVERY_DEVICES = [
  { name: "SIMATIC S7-1500 PLC",   ip: "192.168.10.12", vendor: "Siemens",   model: "6ES7515-2AM02",  firmware: "v2.9.2",  protocol: "S7Comm",      status: "online",  crit: "critical", ports: "102, 443",    zone: "OT-ZONE-A", lastSeen: "2 min ago"  },
  { name: "ControlLogix 5580",      ip: "192.168.10.24", vendor: "Rockwell",  model: "1756-L83E",      firmware: "v32.011", protocol: "EtherNet/IP", status: "online",  crit: "high",     ports: "44818, 2222", zone: "OT-ZONE-A", lastSeen: "1 min ago"  },
  { name: "SIMATIC HMI KTP900",     ip: "192.168.20.5",  vendor: "Siemens",   model: "6AV2-123-2JB03", firmware: "v16.0",   protocol: "Modbus/TCP",  status: "online",  crit: "medium",   ports: "502, 80",     zone: "OT-ZONE-B", lastSeen: "3 min ago"  },
  { name: "PI Data Historian",      ip: "192.168.30.2",  vendor: "OSIsoft",   model: "PI Server 2023", firmware: "2023 R2", protocol: "OPC-UA",      status: "online",  crit: "high",     ports: "4840, 443",   zone: "DMZ",       lastSeen: "5 min ago"  },
  { name: "SEL 751 Feeder Relay",   ip: "192.168.10.45", vendor: "SEL",       model: "751-0-R7",       firmware: "R105",    protocol: "DNP3",        status: "online",  crit: "critical", ports: "20000, 102",  zone: "OT-ZONE-A", lastSeen: "Just now"   },
  { name: "DeltaV DCS Controller",  ip: "192.168.10.67", vendor: "Emerson",   model: "MD-PLC-002",     firmware: "v14.3.1", protocol: "PROFINET",    status: "offline", crit: "medium",   ports: "34964",       zone: "OT-ZONE-C", lastSeen: "47 min ago" },
];

const ASSET_ITEMS = [
  { name: "Siemens S7-1500 PLC",   vendor: "Siemens", model: "6ES7515",      fn: "Main Process Controller", role: "Level 1 Control",     fw: "v2.9.2",  crit: "critical", seg: "OT-ZONE-A", os: "SIMATIC Firmware",    type: "PLC"   },
  { name: "Wonderware HMI Server", vendor: "Aveva",   model: "InTouch 2023", fn: "Operator Interface",       role: "Level 2 Supervision", fw: "2023.1",  crit: "high",     seg: "DMZ",       os: "Windows Server 2019", type: "HMI"   },
  { name: "Emerson DeltaV SCADA",  vendor: "Emerson", model: "DeltaV v14",   fn: "Process Supervision",      role: "Level 3 SCADA",       fw: "v14.3.1", crit: "high",     seg: "OT-ZONE-B", os: "Windows Server 2016", type: "SCADA" },
  { name: "ABB RTU560 Series",     vendor: "ABB",     model: "RTU560C",      fn: "Remote Terminal Unit",     role: "Field Device I/O",    fw: "v12.1.3", crit: "medium",   seg: "OT-ZONE-A", os: "RTU Embedded OS",     type: "RTU"   },
];

const PROTOCOLS = [
  { name: "S7Comm",      port: 102,   devices: 6,  sec: "none",    risk: "critical", desc: "No authentication — replay attack vulnerability",  enc: "None",    auth: "None",            standard: "Siemens Proprietary" },
  { name: "Modbus/TCP",  port: 502,   devices: 18, sec: "none",    risk: "high",     desc: "No authentication or encryption",                  enc: "None",    auth: "None",            standard: "IEC 61158"           },
  { name: "MQTT",        port: 1883,  devices: 3,  sec: "none",    risk: "high",     desc: "Plaintext broker, no TLS configured",               enc: "None",    auth: "None",            standard: "OASIS MQTT v3.1.1"   },
  { name: "EtherNet/IP", port: 44818, devices: 7,  sec: "none",    risk: "medium",   desc: "Allen-Bradley PLC communications",                  enc: "None",    auth: "None",            standard: "ODVA EtherNet/IP"    },
  { name: "DNP3",        port: 20000, devices: 5,  sec: "basic",   risk: "medium",   desc: "Limited authentication support",                    enc: "None",    auth: "Basic Challenge", standard: "IEEE 1815"           },
  { name: "PROFINET",    port: 34964, devices: 4,  sec: "none",    risk: "medium",   desc: "Siemens industrial Ethernet standard",              enc: "None",    auth: "None",            standard: "IEC 61158-6-10"      },
  { name: "OPC-UA",      port: 4840,  devices: 9,  sec: "tls",     risk: "low",      desc: "Certificate-based auth, TLS encrypted",            enc: "TLS 1.2", auth: "X.509 Cert",      standard: "IEC 62541"           },
  { name: "IEC 61850",   port: 102,   devices: 2,  sec: "partial", risk: "low",      desc: "Partial GOOSE security configured",                 enc: "Partial", auth: "Basic",           standard: "IEC 61850"           },
];

const VULNS = [
  { cve: "CVE-2023-44193", sev: "critical", cvss: 9.8, device: "Siemens S7-1500 PLC",    title: "Remote Code Execution via S7Comm",       desc: "Unauthenticated RCE via crafted packet on port 102 — full PLC compromise possible.",    evidence: "Port 102 open; S7Comm traffic without session auth headers confirmed",                    mit: "Apply SA-2023-001 patch. Enable TLS on S7Comm. Restrict port 102.",          eta: "4h" },
  { cve: "CVE-2023-38031", sev: "critical", cvss: 9.1, device: "Modbus Devices (18)",     title: "No Authentication on Modbus Port 502",   desc: "All 18 Modbus devices accept unauthenticated read/write from any host.",                evidence: "Unauthenticated FC 1, 3, 5, 6, 15, 16 accepted from all IPs",                            mit: "Deploy Modbus proxy firewall. Whitelist authorised source IPs.",             eta: "2h" },
  { cve: "CVE-2022-38765", sev: "high",     cvss: 8.2, device: "Wonderware HMI Server",   title: "InTouch Path Traversal Vulnerability",   desc: "Directory traversal exposes config files with OT credentials and process setpoints.",    evidence: "HTTP GET /../../../config.ini returns HTTP 200 with plaintext credentials",              mit: "Update to InTouch 2023 SP1. Restrict web server access via VLAN ACL.",       eta: "6h" },
  { cve: "CVE-2023-29144", sev: "high",     cvss: 7.8, device: "MQTT Broker (Port 1883)", title: "Unencrypted MQTT Communication Channel", desc: "MQTT without TLS — credential interception and MITM injection achievable.",             evidence: "Wireshark confirms plaintext CONNECT packets with credentials on VLAN 20",               mit: "Enable TLS on port 8883. Rotate all MQTT credentials.",                      eta: "3h" },
];

const RECS = [
  { p: 1, title: "Patch S7-1500 Critical RCE",         cat: "Patching",       time: "4 hours", diff: "Medium", risk: 35, impact: "Eliminates highest-risk RCE vector against PLC fleet.",            steps: ["Download SA-2023-001 from Siemens support portal", "Schedule 2-hour maintenance window", "Apply patch to S7-1500 units sequentially", "Enable TLS on S7Comm and verify continuity"] },
  { p: 2, title: "Purdue Model Network Segmentation",   cat: "Network",        time: "3 days",  diff: "Hard",   risk: 28, impact: "Eliminates lateral movement paths between IT/OT zones.",           steps: ["Deploy industrial firewall between DMZ and OT zones", "Configure per IEC 62443 SL2", "Restrict inter-zone traffic to required ports only", "Deploy OT-specific IDS for visibility"] },
  { p: 3, title: "Modbus Authentication Controls",      cat: "Access Control", time: "1 day",   diff: "Medium", risk: 22, impact: "Blocks unauthorised command injection to 18 field devices.",       steps: ["Deploy Modbus proxy firewall inline", "Create IP allowlists for authorised sources", "Block FC 5/6/15/16 from untrusted hosts", "Integrate anomaly detection into SIEM"] },
  { p: 4, title: "Enable TLS on MQTT Broker",           cat: "Encryption",     time: "2 hours", diff: "Easy",   risk: 15, impact: "Encrypts all IoT comms; eliminates credential exposure.",          steps: ["Generate TLS certs via internal CA", "Update broker for mTLS on port 8883", "Update all client configs", "Disable plaintext port 1883"] },
];

// ─── Demo Assets (used in Dashboard / Topology / VulnDB when no real scan has run) ───

const DEMO_ASSETS = [
  { id: "asset-001", hostname: "plc-conveyor-01",  ip: "192.168.10.10", vendor: "Siemens",            model: "S7-1200 CPU 1212C",           criticality: "Critical", status: "active", protocols: ["Modbus TCP", "S7Comm"] },
  { id: "asset-002", hostname: "plc-packaging-02", ip: "192.168.10.11", vendor: "Schneider Electric",  model: "Modicon M221 (TM221CE16R)",   criticality: "High",     status: "active", protocols: ["Modbus TCP"] },
  { id: "asset-003", hostname: "plc-assembly-03",  ip: "192.168.10.20", vendor: "WAGO",               model: "PFC200 (750-8212)",           criticality: "Medium",   status: "active", protocols: ["Modbus TCP", "SNMP"] },
  { id: "asset-004", hostname: "plc-safety-04",    ip: "192.168.10.30", vendor: "Raspberry Pi",       model: "Pi 4 / OpenPLC Runtime v3",  criticality: "Critical", status: "active", protocols: ["Modbus TCP"] },
  { id: "asset-005", hostname: "honeypot-05",      ip: "192.168.10.50", vendor: "Conpot",             model: "Simulated Siemens PLC/HMI",  criticality: "Low",      status: "active", protocols: ["S7Comm"] }
];

// ─── Helpers ──────────────────────────────────────────────────────────────────

function sevBadge(s: string) {
  const m: Record<string, string> = {
    critical: "bg-red-500/15 text-red-400 border-red-500/30",
    high:     "bg-orange-500/15 text-orange-400 border-orange-500/30",
    medium:   "bg-amber-500/15 text-amber-400 border-amber-500/30",
    low:      "bg-blue-500/15 text-blue-400 border-blue-500/30",
  };
  return m[s] ?? "bg-slate-500/15 text-slate-400 border-slate-500/30";
}

function riskText(r: string) {
  const m: Record<string, string> = { critical: "text-red-400", high: "text-orange-400", medium: "text-amber-400", low: "text-green-400" };
  return m[r] ?? "text-slate-400";
}

function detectIntent(q: string): ResponseType {
  const l = q.toLowerCase();
  if (l.includes("scan") || l.includes("discover") || l.includes("topology") || l.includes("inventory")) return "discovery";
  if (l.includes("asset") || l.includes("identify") || l.includes("plc") || l.includes("hmi")) return "assets";
  if (l.includes("protocol") || l.includes("modbus") || l.includes("mqtt") || l.includes("opc")) return "protocols";
  if (l.includes("vulnerab") || l.includes("cve") || l.includes("patch")) return "vulnerabilities";
  if (l.includes("recommend") || l.includes("remediat") || l.includes("harden") || l.includes("plan")) return "recommendations";
  return "text";
}

// ─── Streaming Text Hook ──────────────────────────────────────────────────────

function useStreamText(full: string, enabled: boolean) {
  const [shown, setShown] = useState(enabled ? "" : full);
  
  useEffect(() => {
    if (!enabled) {
      setShown(full);
    }
  }, [enabled, full]);

  useEffect(() => {
    if (!enabled) return;
    
    const t = setInterval(() => {
      setShown(prev => {
        if (prev.length < full.length) {
          // If we're far behind (e.g. real stream chunk arrived), type faster
          const step = Math.max(1, Math.floor((full.length - prev.length) / 5));
          return full.slice(0, prev.length + step);
        }
        return prev;
      });
    }, 15);
    
    return () => clearInterval(t);
  }, [full, enabled]);

  return { shown, done: !enabled };
}

// ─── Vajra Logo ───────────────────────────────────────────────────────────────

function Logo({ size = 32, className = "" }: { size?: number; className?: string }) {
  return (
    <img src={vajraLogo} alt="Vajra OT"
      className={`object-cover rounded-lg ${className}`}
      style={{ width: size, height: size }}/>
  );
}

// ─── Loading Screen ───────────────────────────────────────────────────────────

function LoadingScreen({ onDone }: { onDone: () => void }) {
  useEffect(() => { const t = setTimeout(onDone, 2000); return () => clearTimeout(t); }, [onDone]);
  return (
    <motion.div initial={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.4 }}
      className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-8" style={{ background: "#090E1A" }}>
      <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 0.4 }}
        className="flex flex-col items-center gap-5">
        <motion.div className="w-24 h-24 rounded-2xl overflow-hidden"
          style={{ border: "1.5px solid rgba(212,160,23,0.5)" }}
          animate={{ boxShadow: ["0 0 0 rgba(212,160,23,0)", "0 0 60px rgba(212,160,23,0.45)", "0 0 0 rgba(212,160,23,0)"] }}
          transition={{ duration: 2.2, repeat: Infinity }}>
          <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
        </motion.div>
        <div className="text-center">
          <p className="text-2xl font-bold text-white tracking-tight">Vajra OT</p>
          <p className="text-sm mt-1.5" style={{ color: "rgba(255,255,255,0.35)" }}>OT Security Assessment Console</p>
        </div>
      </motion.div>
      <div className="w-48 h-0.5 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.06)" }}>
        <motion.div className="h-full rounded-full" style={{ background: "linear-gradient(90deg,#D4A017,#F59E0B)" }}
          initial={{ width: "0%" }} animate={{ width: "100%" }} transition={{ duration: 1.7, ease: "easeInOut" }}/>
      </div>
      <p className="text-[11px] tracking-widest" style={{ color: "rgba(255,255,255,0.18)", fontFamily: "JetBrains Mono,monospace" }}>
        INITIALISING SECURITY ENGINE
      </p>
    </motion.div>
  );
}

// ─── Shimmer / Skeleton ───────────────────────────────────────────────────────

function Shimmer({ className = "" }: { className?: string }) {
  return (
    <motion.div className={`rounded-lg bg-muted ${className}`}
      animate={{ opacity: [0.45, 0.8, 0.45] }} transition={{ duration: 1.6, repeat: Infinity }}/>
  );
}

function SkeletonCards({ type }: { type: ResponseType }) {
  if (type === "discovery" || type === "assets") return (
    <div className="space-y-2 mt-4">
      <div className="grid grid-cols-4 gap-2">{[0,1,2,3].map(i => <Shimmer key={i} className="h-14"/>)}</div>
      {[0,1,2,3].map(i => <Shimmer key={i} className="h-11"/>)}
    </div>
  );
  if (type === "vulnerabilities") return (
    <div className="space-y-2 mt-4">
      <div className="grid grid-cols-4 gap-2">{[0,1,2,3].map(i => <Shimmer key={i} className="h-14"/>)}</div>
      {[0,1,2].map(i => <Shimmer key={i} className="h-20"/>)}
    </div>
  );
  return <div className="space-y-2 mt-4">{[0,1,2,3].map(i => <Shimmer key={i} className="h-11"/>)}</div>;
}

// ─── Inline Markdown Renderer ─────────────────────────────────────────────────

function inlineParts(s: string): React.ReactNode {
  return s.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((p, i) => {
    if (p.startsWith("**") && p.endsWith("**")) return <strong key={i} className="font-semibold text-foreground">{p.slice(2,-2)}</strong>;
    if (p.startsWith("`")  && p.endsWith("`"))  return <code key={i} className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-secondary text-primary mx-0.5" style={{ fontFamily:"JetBrains Mono,monospace" }}>{p.slice(1,-1)}</code>;
    return <span key={i}>{p}</span>;
  });
}

function RenderText({ text, cursor }: { text: string; cursor: boolean }) {
  const lines = text.split("\n");
  const nodes: React.ReactNode[] = [];
  let buf: string[] = [];

  function flush() {
    if (!buf.length) return;
    nodes.push(
      <ul key={nodes.length} className="space-y-1.5 my-2">
        {buf.map((item, i) => (
          <li key={i} className="flex items-start gap-2.5 text-sm text-muted-foreground leading-relaxed">
            <span className="flex-shrink-0 font-bold text-primary/60" style={{ transform: "translateY(-1px)" }}>•</span>
            <span>{inlineParts(item)}</span>
          </li>
        ))}
      </ul>
    );
    buf = [];
  }

  lines.forEach((line, i) => {
    const tr = line.trim();
    if (!tr) { flush(); nodes.push(<div key={nodes.length} className="h-2"/>); return; }
    if (tr.startsWith("- ") || tr.startsWith("• ") || tr.startsWith("* ") || /^\d+\.\s/.test(tr)) { 
      buf.push(tr.replace(/^([-•*]|\d+\.)\s/, "")); 
      return; 
    }
    flush();
    const isLast = i === lines.length - 1;
    nodes.push(
      <p key={nodes.length} className="text-sm text-foreground/90 leading-7">
        {inlineParts(tr)}
        {cursor && isLast && (
          <motion.span className="inline-block w-0.5 h-4 bg-primary ml-[2px] align-text-bottom"
            animate={{ opacity: [1, 0, 1] }} transition={{ duration: 0.65, repeat: Infinity }}/>
        )}
      </p>
    );
  });
  flush();
  return <div className="space-y-0.5">{nodes}</div>;
}

// ─── Response Card Components ─────────────────────────────────────────────────

function DiscoveryCards({ devices }: { devices?: any[] }) {
  const open = useContext(RPCtx);
  const stats = [
    { label: "Devices",   value: devices ? devices.length.toString() : "47", color: "#3B82F6" },
    { label: "VLANs",     value: "3",  color: "#06B6D4" },
    { label: "Protocols", value: devices ? Array.from(new Set(devices.flatMap(d => d.protocols || []))).length.toString() || "1" : "8",  color: "#8B5CF6" },
    { label: "High Risk", value: devices ? devices.filter(d => d.criticality === "Critical" || d.criticality === "High").length.toString() : "12", color: "#EF4444" },
  ];
  const items = devices ? devices.map(d => {
    const protocols = d.protocols || [];
    return {
      name: d.hostname || d.id,
      ip: d.ip,
      vendor: d.vendor || "Unknown",
      model: d.model || "Unknown",
      firmware: d.firmware_version || "Unknown",
      protocol: protocols.length > 0 ? protocols.join(", ") : (d.ports ? d.ports.join(", ") : "Unknown"),
      status: d.status === "active" ? "online" : "offline",
      crit: (d.criticality || "medium").toLowerCase(),
      ports: d.ports ? d.ports.join(", ") : "Unknown",
      zone: d.hostname?.includes("scada") || d.hostname?.includes("historian") ? "DMZ" : d.hostname?.includes("hmi") ? "OT-ZONE-B" : "OT-ZONE-A",
      lastSeen: d.last_seen ? new Date(d.last_seen).toLocaleTimeString() : "Just now"
    };
  }) : DISCOVERY_DEVICES;

  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-4 space-y-3">
      <div className="grid grid-cols-4 gap-2">
        {stats.map(s => (
          <div key={s.label} className="bg-card border border-border rounded-xl p-3 text-center">
            <p className="text-xl font-bold" style={{ color: s.color, fontFamily: "JetBrains Mono,monospace" }}>{s.value}</p>
            <p className="text-[11px] text-muted-foreground mt-1">{s.label}</p>
          </div>
        ))}
      </div>
      <div className="rounded-xl border border-border overflow-hidden bg-card divide-y divide-border">
        {items.map((d, i) => (
          <motion.button key={d.ip} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.04*i }}
            onClick={() => open?.({ type: "device", data: d })}
            className="w-full flex items-center gap-3 px-4 py-3 hover:bg-secondary/60 text-left group transition-colors">
            <span className={`w-2 h-2 rounded-full flex-shrink-0 ${d.status === "online" ? "bg-green-500" : "bg-slate-500"}`}/>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-foreground truncate">{d.name}</p>
              <p className="text-[11px] text-muted-foreground mt-0.5" style={{ fontFamily: "JetBrains Mono,monospace" }}>{d.ip} · {d.vendor}</p>
            </div>
            <span className="hidden sm:block text-[11px] px-2 py-0.5 rounded-md font-mono bg-secondary text-muted-foreground flex-shrink-0" style={{ fontFamily: "JetBrains Mono,monospace" }}>{d.protocol}</span>
            <span className={`text-[11px] px-2 py-0.5 rounded-md border flex-shrink-0 ${sevBadge(d.crit)}`}>{d.crit}</span>
            <ChevronRight className="w-3.5 h-3.5 text-muted-foreground opacity-0 group-hover:opacity-60 flex-shrink-0 transition-opacity"/>
          </motion.button>
        ))}
      </div>
    </motion.div>
  );
}

function AssetCards({ assets }: { assets?: any[] }) {
  const open = useContext(RPCtx);
  const items = assets ? assets.map(a => {
    return {
      name: a.hostname || a.id,
      vendor: a.vendor || "Unknown",
      model: a.model || "Unknown",
      fn: a.process_description || a.functional_role || "Process Controller",
      role: a.functional_role || "Unknown",
      fw: a.firmware_version || "Unknown",
      crit: (a.criticality || "medium").toLowerCase(),
      seg: a.hostname?.includes("scada") || a.hostname?.includes("historian") ? "DMZ" : a.hostname?.includes("hmi") ? "OT-ZONE-B" : "OT-ZONE-A",
      os: a.banner || "Unknown",
      type: a.device_type || "PLC"
    };
  }) : ASSET_ITEMS;

  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
      {items.map((a, i) => (
        <motion.button key={a.name} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.06*i }}
          onClick={() => open?.({ type: "asset", data: a })}
          className="bg-card border border-border rounded-xl p-4 text-left hover:border-primary/40 transition-all space-y-2.5 group">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-foreground truncate">{a.name}</p>
              <p className="text-[11px] text-muted-foreground mt-0.5">{a.vendor} · {a.model}</p>
            </div>
            <span className={`text-[11px] px-2 py-0.5 rounded-md border flex-shrink-0 ${sevBadge(a.crit)}`}>{a.crit}</span>
          </div>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-[11px]">
            {[["Function", a.fn], ["Role", a.role], ["Firmware", a.fw], ["Segment", a.seg]].map(([k, v]) => (
              <div key={k}><p className="text-muted-foreground">{k}</p><p className="font-medium mt-0.5 truncate text-foreground">{v}</p></div>
            ))}
          </div>
        </motion.button>
      ))}
    </motion.div>
  );
}

function ProtocolCards({ assets }: { assets?: any[] }) {
  const open = useContext(RPCtx);
  
  const getItems = () => {
    if (!assets) return PROTOCOLS;
    const protocolMap: Record<string, any> = {};
    assets.forEach(a => {
      const protos = a.protocols || (a.ports ? [a.ports.join(", ")] : []);
      protos.forEach((p: string) => {
        if (!protocolMap[p]) {
          protocolMap[p] = { name: p, port: a.ports?.[0] || 502, devices: 0, sec: "none", risk: "medium", desc: "Industrial traffic detected", enc: "None", auth: "None", standard: "Fieldbus Standard" };
        }
        protocolMap[p].devices += 1;
      });
    });

    return Object.values(protocolMap).map(p => {
      if (p.name === "Modbus/TCP" || p.name === "Modbus TCP") {
        return { ...p, name: "Modbus/TCP", port: 502, sec: "none", risk: "critical", desc: "No authentication or encryption", standard: "IEC 61158" };
      } else if (p.name === "OPC UA" || p.name === "OPC-UA") {
        return { ...p, name: "OPC-UA", port: 4840, sec: "tls", risk: "low", desc: "Certificate-based auth, TLS encrypted", enc: "TLS 1.2", auth: "X.509 Cert", standard: "IEC 62541" };
      } else if (p.name === "SNMP") {
        return { ...p, name: "SNMP", port: 161, sec: "partial", risk: "medium", desc: "Community string authentication", auth: "Community String", standard: "IETF RFC 3411" };
      }
      return p;
    });
  };

  const items = getItems();

  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}
      className="mt-4 rounded-xl border border-border overflow-hidden bg-card divide-y divide-border">
      {items.map((p, i) => (
        <motion.button key={p.name} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.04*i }}
          onClick={() => open?.({ type: "protocol", data: p })}
          className="w-full flex items-center gap-3 px-4 py-3 hover:bg-secondary/60 text-left group transition-colors">
          <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
            p.risk === "critical" ? "bg-red-500/12" : p.risk === "high" ? "bg-orange-500/12" : p.risk === "medium" ? "bg-amber-500/12" : "bg-green-500/12"
          }`}>
            <Wifi className={`w-3.5 h-3.5 ${riskText(p.risk)}`}/>
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-sm font-mono font-semibold text-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{p.name}</span>
              <span className="text-[11px] text-muted-foreground">:{p.port} · {p.devices} devices</span>
            </div>
            <p className="text-[11px] text-muted-foreground mt-0.5 truncate">{p.desc}</p>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            <span className={`text-[11px] px-2 py-0.5 rounded-md border ${sevBadge(p.risk)}`}>{p.risk}</span>
            <span className={`hidden sm:flex text-[11px] px-2 py-0.5 rounded-md border items-center gap-1 ${
              p.sec === "tls" ? "bg-green-500/12 text-green-400 border-green-500/25" :
              p.sec === "none" ? "bg-red-500/12 text-red-400 border-red-500/25" : "bg-amber-500/12 text-amber-400 border-amber-500/25"
            }`}><Lock className="w-2.5 h-2.5"/>{p.sec === "tls" ? "TLS" : p.sec === "none" ? "None" : "Partial"}</span>
          </div>
          <ChevronRight className="w-3.5 h-3.5 text-muted-foreground opacity-0 group-hover:opacity-60 transition-opacity flex-shrink-0"/>
        </motion.button>
      ))}
    </motion.div>
  );
}

function VulnCards({ findings, assets }: { findings?: any[]; assets?: any[] }) {
  const open = useContext(RPCtx);
  
  const getSummary = () => {
    if (!findings) {
      return [
        { label: "Critical", count: 3, color: "#EF4444" }, { label: "High",   count: 7,  color: "#F97316" },
        { label: "Medium",   count: 12, color: "#EAB308" }, { label: "Low",    count: 8,  color: "#3B82F6" },
      ];
    }
    const critical = findings.filter(f => f.severity === "Critical").length;
    const high = findings.filter(f => f.severity === "High").length;
    const medium = findings.filter(f => f.severity === "Medium").length;
    const low = findings.filter(f => f.severity === "Low").length;
    return [
      { label: "Critical", count: critical, color: "#EF4444" },
      { label: "High",     count: high,     color: "#F97316" },
      { label: "Medium",   count: medium,   color: "#EAB308" },
      { label: "Low",      count: low,      color: "#3B82F6" },
    ];
  };

  const getItems = () => {
    if (!findings) return VULNS;
    const assetsMap = new Map((assets || []).map(a => [a.id, a]));
    return findings.map(f => {
      const asset = assetsMap.get(f.asset_id);
      const assetName = asset ? (asset.hostname || asset.id) : f.asset_id;
      const assetVendorModel = asset ? `${asset.vendor} ${asset.model}` : "Unknown Device";
      return {
        cve: f.cve || "N/A",
        sev: (f.severity || "medium").toLowerCase(),
        cvss: f.cvss_score || (f.severity === "Critical" ? 9.8 : f.severity === "High" ? 8.2 : 5.0),
        device: `${assetName} (${assetVendorModel})`,
        title: f.title,
        desc: f.description,
        evidence: f.evidence || "Evidence recorded on port sweep.",
        mit: f.recommendation || f.mitigation || "Mitigate risk via configuration hardening.",
        eta: f.estimated_fix_hours ? f.estimated_fix_hours + "h" : "4h"
      };
    });
  };

  const summary = getSummary();
  const items = getItems();

  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-4 space-y-3">
      <div className="grid grid-cols-4 gap-2">
        {summary.map(s => (
          <div key={s.label} className="bg-card border border-border rounded-xl p-3 text-center">
            <p className="text-xl font-bold" style={{ color: s.color, fontFamily: "JetBrains Mono,monospace" }}>{s.count}</p>
            <p className="text-[11px] text-muted-foreground mt-1">{s.label}</p>
          </div>
        ))}
      </div>
      <div className="space-y-2">
        {items.map((v, i) => (
          <motion.button key={v.cve + i} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.06*i }}
            onClick={() => open?.({ type: "vuln", data: v })}
            className={`w-full bg-card border rounded-xl p-4 text-left group hover:shadow-sm transition-all space-y-2 ${
              v.sev === "critical" ? "border-red-500/30 hover:border-red-500/50" :
              v.sev === "high"     ? "border-orange-500/25 hover:border-orange-500/40" :
              "border-border hover:border-primary/30"
            }`}>
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2 flex-wrap">
                <span className={`text-[11px] px-2 py-0.5 rounded-md border font-semibold ${sevBadge(v.sev)}`}>{v.sev.toUpperCase()}</span>
                <span className="text-[11px] font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{v.cve}</span>
                <span className="text-[11px] px-2 py-0.5 rounded-md bg-secondary border border-border font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>CVSS {v.cvss}</span>
              </div>
              <ChevronRight className="w-4 h-4 text-muted-foreground opacity-0 group-hover:opacity-60 flex-shrink-0"/>
            </div>
            <p className="text-sm font-semibold text-foreground">{v.title}</p>
            <p className="text-[12px] text-muted-foreground leading-relaxed line-clamp-2">{v.desc}</p>
            <div className="flex items-center gap-4 text-[11px] pt-1 border-t border-border">
              <span className="text-muted-foreground">Device: <span className="font-mono text-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{v.device}</span></span>
              <span className="text-primary font-mono" style={{ fontFamily: "JetBrains Mono,monospace" }}>Fix: {v.eta}</span>
            </div>
          </motion.button>
        ))}
      </div>
    </motion.div>
  );
}

function RecommendationCards({ recommendations }: { recommendations?: any[] }) {
  const [exp, setExp] = useState<number | null>(null);
  
  const getItems = () => {
    if (!recommendations) return RECS;
    return recommendations.map(r => {
      return {
        p: r.priority_rank,
        title: r.title,
        cat: r.action || "Mitigation Plan",
        time: r.estimated_hours ? `${r.estimated_hours} hours` : "4 hours",
        diff: r.estimated_hours > 8 ? "Hard" : r.estimated_hours > 2 ? "Medium" : "Easy",
        risk: r.risk_reduction || 40,
        impact: r.description || "Urgent fix required to secure process.",
        steps: r.steps || []
      };
    });
  };

  const items = getItems();

  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-4 space-y-2">
      {items.map((r, i) => (
        <motion.div key={r.p} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.06*i }}
          className="bg-card border border-border rounded-xl overflow-hidden">
          <button onClick={() => setExp(exp === r.p ? null : r.p)}
            className="w-full flex items-center gap-3 px-4 py-3.5 text-left hover:bg-secondary/50 transition-colors">
            <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground text-[11px] font-bold flex items-center justify-center flex-shrink-0">{r.p}</span>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-foreground truncate">{r.title}</p>
              <div className="flex items-center gap-3 mt-1.5 flex-wrap text-[11px]">
                <span className="px-2 py-0.5 rounded-md bg-primary/10 text-primary border border-primary/20">{r.cat}</span>
                <span className="text-muted-foreground flex items-center gap-1"><Clock className="w-3 h-3"/>{r.time}</span>
                <span className={r.diff === "Easy" ? "text-green-400" : r.diff === "Medium" ? "text-amber-400" : "text-red-400"}>{r.diff}</span>
                <span className="text-green-400 font-semibold">↓{r.risk}% risk</span>
              </div>
            </div>
            <motion.div animate={{ rotate: exp === r.p ? 90 : 0 }} transition={{ duration: 0.2 }}>
              <ChevronRight className="w-4 h-4 text-muted-foreground flex-shrink-0"/>
            </motion.div>
          </button>
          <AnimatePresence>
            {exp === r.p && (
              <motion.div initial={{ height: 0 }} animate={{ height: "auto" }} exit={{ height: 0 }} className="overflow-hidden">
                <div className="px-4 pb-4 pt-3 border-t border-border space-y-3">
                  <p className="text-[12px] text-muted-foreground leading-relaxed">{r.impact}</p>
                  <div className="space-y-2">
                    {r.steps.map((s: string, j: number) => (
                      <div key={j} className="flex items-start gap-2.5">
                        <span className="w-5 h-5 rounded-full bg-primary/15 text-primary text-[10px] font-bold flex items-center justify-center flex-shrink-0 mt-0.5">{j+1}</span>
                        <span className="text-[12px] text-muted-foreground leading-relaxed">{s}</span>
                      </div>
                    ))}
                  </div>
                  <div className="flex gap-2 pt-1">
                    <button className="flex items-center gap-1.5 text-[12px] px-3.5 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90 font-medium"><ArrowRight className="w-3.5 h-3.5"/>Apply</button>
                    <button className="flex items-center gap-1.5 text-[12px] px-3.5 py-2 rounded-lg border border-border hover:bg-secondary transition-colors text-muted-foreground"><Award className="w-3.5 h-3.5"/>Assign</button>
                    <button className="flex items-center gap-1.5 text-[12px] px-3.5 py-2 rounded-lg border border-border hover:bg-secondary transition-colors text-muted-foreground"><Download className="w-3.5 h-3.5"/>Export</button>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      ))}
    </motion.div>
  );
}

// ─── Right Detail Panel ───────────────────────────────────────────────────────

function DetailRow({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex items-start justify-between gap-3 py-2.5 border-b border-border last:border-0">
      <span className="text-[11px] text-muted-foreground uppercase tracking-wide flex-shrink-0">{label}</span>
      <span className={`text-[12px] font-medium text-right text-foreground ${mono ? "font-mono" : ""}`}
        style={mono ? { fontFamily: "JetBrains Mono,monospace" } : {}}>{value}</span>
    </div>
  );
}

function RightPanel({ item, onClose }: { item: RightPanelItem; onClose: () => void }) {
  const d = item.data;
  return (
    <motion.div initial={{ width: 0, opacity: 0 }} animate={{ width: 300, opacity: 1 }} exit={{ width: 0, opacity: 0 }}
      transition={{ type: "spring", damping: 30, stiffness: 290 }}
      className="hidden xl:flex flex-col border-l border-border bg-card overflow-hidden flex-shrink-0"
      style={{ minWidth: 0 }}>
      <div style={{ minWidth: 300 }} className="flex flex-col h-full">
        <div className="h-14 flex items-center justify-between px-4 border-b border-border flex-shrink-0">
          <div className="flex items-center gap-2.5">
            <img src={vajraLogo} alt="Vajra OT" className="w-5 h-5 rounded object-cover flex-shrink-0"/>
            <span className="text-sm font-semibold capitalize">{item.type} Detail</span>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-secondary text-muted-foreground transition-colors"><X className="w-4 h-4"/></button>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {item.type === "device" && <>
            <div className="flex items-start justify-between gap-2">
              <div><p className="text-base font-bold text-foreground">{d.name}</p><p className="text-[12px] text-muted-foreground mt-1 font-mono" style={{ fontFamily: "JetBrains Mono,monospace" }}>{d.ip}</p></div>
              <span className={`text-[11px] px-2 py-0.5 rounded-md border ${sevBadge(d.crit)}`}>{d.crit}</span>
            </div>
            <div className="bg-background rounded-xl border border-border px-4 divide-y divide-border">
              {[["Vendor",d.vendor,false],["Model",d.model,true],["Firmware",d.firmware,true],["Protocol",d.protocol,true],["Zone",d.zone,true],["Ports",d.ports,true],["Last Seen",d.lastSeen,false]].map(([k,v,m]) =>
                <DetailRow key={k as string} label={k as string} value={v as string} mono={m as boolean}/>
              )}
              <div className="flex items-center justify-between py-2.5">
                <span className="text-[11px] text-muted-foreground uppercase tracking-wide">Status</span>
                <span className={`flex items-center gap-1.5 text-[12px] font-medium ${d.status === "online" ? "text-green-400" : "text-slate-400"}`}>
                  <span className={`w-1.5 h-1.5 rounded-full ${d.status === "online" ? "bg-green-500" : "bg-slate-400"}`}/>{d.status}
                </span>
              </div>
            </div>
            <div className="flex gap-2">
              <button className="flex-1 flex items-center justify-center gap-1.5 text-[12px] px-3 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90 font-medium"><Eye className="w-3.5 h-3.5"/>Deep Scan</button>
              <button className="flex items-center text-[12px] px-3 py-2 rounded-lg border border-border hover:bg-secondary text-muted-foreground transition-colors"><Download className="w-3.5 h-3.5"/></button>
            </div>
          </>}
          {item.type === "vuln" && <>
            <div>
              <div className="flex flex-wrap gap-2 mb-3">
                <span className={`text-[11px] px-2 py-0.5 rounded-md border font-semibold ${sevBadge(d.sev)}`}>{d.sev?.toUpperCase()}</span>
                <span className="text-[11px] font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{d.cve}</span>
                <span className="text-[11px] px-2 py-0.5 rounded-md bg-secondary border border-border font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>CVSS {d.cvss}</span>
              </div>
              <p className="text-sm font-bold text-foreground leading-snug">{d.title}</p>
            </div>
            <p className="text-[12px] text-muted-foreground leading-relaxed">{d.desc}</p>
            <div className="bg-background rounded-xl border border-border px-4 divide-y divide-border">
              <DetailRow label="Affected" value={d.device}/><DetailRow label="Est. Fix" value={d.eta} mono/>
            </div>
            <div><p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">Evidence</p>
              <div className="bg-background border border-border rounded-lg px-3 py-2.5 text-[11px] font-mono text-primary/80 leading-relaxed" style={{ fontFamily: "JetBrains Mono,monospace" }}>{d.evidence}</div></div>
            <div><p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">Mitigation</p>
              <div className="bg-amber-500/5 border border-amber-500/20 rounded-lg px-3 py-2.5 text-[12px] text-foreground leading-relaxed">{d.mit}</div></div>
            <div className="flex gap-2">
              <button className="flex-1 flex items-center justify-center gap-1.5 text-[12px] px-3 py-2 rounded-lg bg-primary text-primary-foreground hover:opacity-90 font-medium"><ArrowRight className="w-3.5 h-3.5"/>Remediate</button>
              <button className="flex items-center text-[12px] px-3 py-2 rounded-lg border border-border hover:bg-secondary text-muted-foreground transition-colors"><ExternalLink className="w-3.5 h-3.5"/></button>
            </div>
          </>}
          {(item.type === "asset" || item.type === "protocol") && (
            <p className="text-sm text-muted-foreground pt-2">Select a row in the chat to inspect its full detail.</p>
          )}
        </div>
      </div>
    </motion.div>
  );
}

// ─── Message Bubble ───────────────────────────────────────────────────────────

function MessageBubble({ msg, onAuthResponse, onRegenerate }: { msg: Message & any; onAuthResponse?: (resp: string) => void; onRegenerate?: () => void }) {
  const { shown, done } = useStreamText(msg.content, msg.isNew === true);
  const [copied, setCopied] = useState(false);
  const [logsExpanded, setLogsExpanded] = useState(true);
  function copy() { navigator.clipboard.writeText(msg.content); setCopied(true); setTimeout(() => setCopied(false), 2000); }

  /* User — right-aligned rounded pill */
  if (msg.role === "user") {
    return (
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.22 }} className="flex justify-end">
        <div className="max-w-[72%] sm:max-w-[60%] bg-secondary text-foreground rounded-3xl rounded-tr-lg px-5 py-3 text-sm leading-relaxed shadow-sm">
          {msg.content}
        </div>
      </motion.div>
    );
  }

  /* AI — no bubble, avatar + streaming text */
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.22 }} className="flex gap-4 group">
      <div className="w-8 h-8 rounded-xl overflow-hidden flex-shrink-0 mt-0.5 shadow-sm"
        style={{ border: "1px solid rgba(212,160,23,0.35)" }}>
        <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
      </div>
      <div className="flex-1 min-w-0 pt-0.5">
        <div className="flex items-center gap-2 mb-2">
          <span className="text-xs font-semibold text-amber-400">Vajra OT</span>
          <span className="text-[11px] text-muted-foreground">{msg.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
          {msg.data_source && (
            <span className={`ml-2 text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase tracking-wider ${
              msg.data_source === "simulated"
                ? "border-amber-500/30 bg-amber-500/10 text-amber-500"
                : "border-green-500/30 bg-green-500/10 text-green-400"
            }`}>
              {msg.data_source === "simulated" ? "Simulated Data" : "Real Testbed"}
            </span>
          )}
        </div>
        
        {/* Render status logs if they exist */}
        {msg.statusLogs && msg.statusLogs.length > 0 && (
          <div className="mb-3 rounded-xl border border-border/50 bg-secondary/15 overflow-hidden shadow-sm transition-all duration-300 max-w-xl">
            {/* Header toggle */}
            <button
              onClick={() => setLogsExpanded(!logsExpanded)}
              className="w-full flex items-center justify-between px-3.5 py-2.5 hover:bg-secondary/30 transition-colors text-[11px] font-bold text-amber-500/80 cursor-pointer select-none"
            >
              <div className="flex items-center gap-2">
                <Cpu className={`w-3.5 h-3.5 ${!done ? "animate-spin text-amber-500" : "text-emerald-500"}`} />
                <span>
                  {!done ? "Security Analyst Reasoning Process..." : "Reasoning steps completed"}
                </span>
              </div>
              <div className="flex items-center gap-1.5 text-muted-foreground font-mono text-[9px]">
                <span>{msg.statusLogs.length} steps</span>
                <ChevronDown className={`w-3.5 h-3.5 transition-transform duration-200 ${logsExpanded ? "rotate-180" : ""}`} />
              </div>
            </button>

            {/* Steps list container */}
            <AnimatePresence>
              {logsExpanded && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  className="border-t border-border/30 px-3.5 py-2.5 bg-secondary/5 text-[10.5px] font-mono text-muted-foreground/80 space-y-1.5 max-h-48 overflow-y-auto"
                  style={{ fontFamily: "JetBrains Mono, monospace" }}
                >
                  {msg.statusLogs.map((log: any, idx: number) => (
                    <div key={idx} className="flex items-start gap-1.5 leading-relaxed">
                      <span className="text-blue-400/90 font-bold">[{log.agent}]:</span>
                      <span>{log.message}</span>
                    </div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        <RenderText text={shown} cursor={!done}/>

        {/* Render interactive authorization buttons for governance prompts */}
        {msg.authRequest && (
          <div className="flex gap-2 mt-3.5 pt-3 border-t border-border/20">
            <button 
              onClick={() => onAuthResponse?.("y")}
              className="flex items-center gap-1 text-[11px] px-3.5 py-2 rounded-lg bg-green-600 text-white hover:opacity-90 font-medium cursor-pointer transition-all shadow-sm"
            >
              <Check className="w-3.5 h-3.5" /> Approve Scan
            </button>
            <button 
              onClick={() => onAuthResponse?.("n")}
              className="flex items-center gap-1 text-[11px] px-3.5 py-2 rounded-lg border border-red-500/30 bg-red-500/10 text-red-400 hover:bg-red-500/20 font-medium cursor-pointer transition-all"
            >
              <X className="w-3.5 h-3.5" /> Deny Scan
            </button>
          </div>
        )}

        <AnimatePresence>
          {done && msg.responseType && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }}>
              {msg.responseType === "discovery"       && <DiscoveryCards devices={msg.devices}/>}
              {msg.responseType === "assets"          && <AssetCards assets={msg.assets}/>}
              {msg.responseType === "protocols"       && <ProtocolCards assets={msg.assets}/>}
              {msg.responseType === "vulnerabilities" && <VulnCards findings={msg.findings} assets={msg.assets}/>}
              {msg.responseType === "recommendations" && <RecommendationCards recommendations={msg.recommendations}/>}
            </motion.div>
          )}
        </AnimatePresence>
        {!done && msg.responseType && <SkeletonCards type={msg.responseType}/>}
        <div className="flex items-center gap-1 mt-3 opacity-0 group-hover:opacity-100 transition-opacity">
          <button onClick={copy} className="flex items-center gap-1.5 text-[11px] text-muted-foreground hover:text-foreground px-2 py-1 rounded-md hover:bg-secondary transition-colors">
            {copied ? <Check className="w-3 h-3"/> : <Copy className="w-3 h-3"/>}{copied ? "Copied" : "Copy"}
          </button>
          <button onClick={onRegenerate} className="flex items-center gap-1.5 text-[11px] text-muted-foreground hover:text-foreground px-2 py-1 rounded-md hover:bg-secondary transition-colors"><RefreshCw className="w-3 h-3"/>Regenerate</button>
          <button className="p-1 rounded-md hover:bg-secondary text-muted-foreground hover:text-green-400 transition-colors"><ThumbsUp className="w-3.5 h-3.5"/></button>
          <button className="p-1 rounded-md hover:bg-secondary text-muted-foreground hover:text-red-400 transition-colors"><ThumbsDown className="w-3.5 h-3.5"/></button>
        </div>
      </div>
    </motion.div>
  );
}

function TypingBubble() {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="flex gap-4">
      <div className="w-8 h-8 rounded-xl overflow-hidden flex-shrink-0"
        style={{ border: "1px solid rgba(212,160,23,0.35)" }}>
        <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
      </div>
      <div className="flex items-center gap-1.5 py-3 px-1">
        {[0, 1, 2].map(i => (
          <motion.span key={i} className="w-2 h-2 rounded-full" style={{ background: "rgba(212,160,23,0.6)" }}
            animate={{ scale: [1, 1.45, 1], opacity: [0.4, 1, 0.4] }}
            transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.18 }}/>
        ))}
      </div>
    </motion.div>
  );
}

// ─── Background Watermark Animation ──────────────────────────────────────────

function BackgroundWatermark({ isDark }: { isDark: boolean }) {
  const rgb = isDark ? "59,130,246" : "37,99,235";
  const hexOpacity   = isDark ? 0.04  : 0.06;
  const logoOpacity  = isDark ? 0.022 : 0.035;
  const textOpacity  = isDark ? 0.025 : 0.04;
  const scanOpacity  = isDark ? 0.28  : 0.2;

  // random-ish node positions for pulsing dots
  const nodes = [
    { cx: "12%", cy: "18%" }, { cx: "34%", cy: "8%"  }, { cx: "67%", cy: "15%" },
    { cx: "88%", cy: "28%" }, { cx: "78%", cy: "72%" }, { cx: "55%", cy: "82%" },
    { cx: "22%", cy: "78%" }, { cx: "8%",  cy: "55%" }, { cx: "92%", cy: "50%" },
    { cx: "45%", cy: "45%" },
  ];

  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden" style={{ zIndex: 0 }}>

      {/* ── 1. Hex grid ── */}
      <svg className="absolute inset-0 w-full h-full" style={{ opacity: hexOpacity }}>
        <defs>
          <pattern id="vajra-hex-bg" width="58" height="50" patternUnits="userSpaceOnUse">
            <polygon
              points="29,2 56,15 56,35 29,48 2,35 2,15"
              stroke={`rgb(${rgb})`} strokeWidth="0.65" fill="none"
            />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#vajra-hex-bg)" />
      </svg>

      {/* ── 2. Pulsing nodes at hex intersections ── */}
      <svg className="absolute inset-0 w-full h-full" style={{ opacity: isDark ? 0.18 : 0.12 }}>
        {nodes.map((n, i) => (
          <motion.circle key={i} cx={n.cx} cy={n.cy} r={2.5}
            fill={`rgb(${rgb})`}
            animate={{ r: [2.5, 5, 2.5], opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 2.5 + i * 0.4, repeat: Infinity, delay: i * 0.35, ease: "easeInOut" }}
          />
        ))}
      </svg>

      {/* ── 3. Large centred ghost logo ── */}
      <div className="absolute inset-0 flex items-center justify-center">
        <motion.img
          src={vajraLogo} alt=""
          className="object-contain rounded-3xl select-none pointer-events-none"
          style={{ width: 320, height: 320 }}
          animate={{ opacity: [logoOpacity * 0.7, logoOpacity * 1.6, logoOpacity * 0.7], scale: [1, 1.018, 1] }}
          transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
        />
      </div>

      {/* ── 4. Slow horizontal scanning line ── */}
      <motion.div
        className="absolute left-0 right-0"
        style={{
          height: "1px",
          background: `linear-gradient(90deg, transparent 0%, rgba(${rgb},${scanOpacity}) 35%, rgba(${rgb},${scanOpacity}) 65%, transparent 100%)`,
        }}
        animate={{ top: ["-2px", "calc(100% + 2px)"] }}
        transition={{ duration: 14, repeat: Infinity, ease: "linear", repeatDelay: 5 }}
      />

      {/* ── 5. Ghost logo — bottom-right corner ── */}
      <div className="absolute bottom-6 right-8 select-none pointer-events-none">
        <img src={vajraLogo} alt="" className="w-24 h-24 object-contain rounded-xl"
          style={{ opacity: textOpacity * 2 }}/>
      </div>

      {/* ── 6. Top-left corner bracket decoration ── */}
      <svg className="absolute top-4 left-4" width="48" height="48"
        style={{ opacity: isDark ? 0.07 : 0.09 }}>
        <path d={`M2 24 L2 2 L24 2`} stroke={`rgb(${rgb})`} strokeWidth="1.5" fill="none" strokeLinecap="round"/>
      </svg>
      <svg className="absolute bottom-4 right-[calc(3.8rem*5+2rem+2rem)] translate-x-0" width="48" height="48"
        style={{ opacity: isDark ? 0.07 : 0.09 }}>
        <path d={`M46 24 L46 46 L24 46`} stroke={`rgb(${rgb})`} strokeWidth="1.5" fill="none" strokeLinecap="round"/>
      </svg>
    </div>
  );
}

// ─── Sidebar — full ChatGPT-style with all sections ──────────────────────────

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-[10px] font-bold tracking-[0.12em] text-muted-foreground/50 uppercase px-2 mb-1.5 mt-0.5">
      {children}
    </p>
  );
}

function Sidebar({
  isDark, onToggleTheme, currentPage, onNavigate,
  activeConvId, onSelectConv, onNewChat, onMobileClose,
  savedConvs = [], onDeleteConv, onRenameConv,
}: {
  isDark: boolean;
  onToggleTheme: () => void;
  currentPage: Page;
  onNavigate: (p: Page) => void;
  activeConvId: string | null;
  onSelectConv: (id: string) => void;
  onNewChat: () => void;
  onMobileClose?: () => void;
  savedConvs?: ConvItem[];
  onDeleteConv?: (id: string) => void;
  onRenameConv?: (id: string, newTitle: string) => void;
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameVal, setRenameVal] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  function startRename(c: ConvItem) {
    setRenamingId(c.id);
    setRenameVal(c.title);
  }

  function commitRename(id: string) {
    if (renameVal.trim() && onRenameConv) onRenameConv(id, renameVal.trim());
    setRenamingId(null);
  }

  // Only real user-created sessions are shown
  const allConvs = [...savedConvs];

  const pinned = allConvs.filter(c => c.pinned);
  const recent = allConvs.filter(c => !c.pinned).filter(c =>
    !searchQuery || c.title.toLowerCase().includes(searchQuery.toLowerCase())
  );
  const filteredPinned = pinned.filter(c =>
    !searchQuery || c.title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Shared conv item renderer
  const ConvRow = ({ c }: { c: ConvItem }) => {
    const isActive = activeConvId === c.id;
    const isRenaming = renamingId === c.id;
    const isConfirming = confirmDeleteId === c.id;

    return (
      <div key={c.id} className={`group relative rounded-lg transition-colors ${
        isActive ? "bg-primary/13" : "hover:bg-secondary/60"
      }`}>
        {isConfirming ? (
          <div className="px-3 py-2">
            <p className="text-[12px] text-red-400 font-semibold mb-1.5">Delete this chat?</p>
            <div className="flex gap-1.5">
              <button
                onClick={() => { onDeleteConv?.(c.id); setConfirmDeleteId(null); }}
                className="flex-1 text-[11px] py-1 rounded-md bg-red-500/20 text-red-400 hover:bg-red-500/30 font-bold transition-colors border border-red-500/30"
              >Delete</button>
              <button
                onClick={() => setConfirmDeleteId(null)}
                className="flex-1 text-[11px] py-1 rounded-md bg-secondary/80 text-muted-foreground hover:text-foreground transition-colors border border-border"
              >Cancel</button>
            </div>
          </div>
        ) : isRenaming ? (
          <div className="px-3 py-2">
            <input
              autoFocus
              value={renameVal}
              onChange={e => setRenameVal(e.target.value)}
              onKeyDown={e => {
                if (e.key === "Enter") commitRename(c.id);
                if (e.key === "Escape") setRenamingId(null);
              }}
              className="w-full text-[13px] bg-secondary/80 border border-primary/40 rounded px-2 py-1 outline-none text-foreground"
            />
            <div className="flex gap-1.5 mt-1.5">
              <button
                onClick={() => commitRename(c.id)}
                className="flex-1 text-[11px] py-1 rounded-md bg-primary/20 text-primary hover:bg-primary/30 font-bold transition-colors border border-primary/30"
              >Save</button>
              <button
                onClick={() => setRenamingId(null)}
                className="flex-1 text-[11px] py-1 rounded-md bg-secondary/80 text-muted-foreground hover:text-foreground transition-colors border border-border"
              >Cancel</button>
            </div>
          </div>
        ) : (
          <button
            onClick={() => { onSelectConv(c.id); onNavigate("chat"); onMobileClose?.(); }}
            className="w-full flex items-start gap-2.5 px-3 py-2 rounded-lg text-sm"
          >
            <MessageSquare className="w-3.5 h-3.5 flex-shrink-0 mt-0.5 opacity-50"/>
            <span className="flex-1 min-w-0 text-left">
              <span className={`block truncate text-[13px] ${ isActive ? "font-semibold text-foreground" : "text-foreground/80 group-hover:text-foreground"}`}>{c.title}</span>
              <span className="text-[11px] text-muted-foreground">{c.time}</span>
            </span>
            {/* Action buttons — only visible on hover */}
            <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity ml-1">
              <span
                role="button"
                title="Rename"
                onClick={e => { e.stopPropagation(); startRename(c); }}
                className="p-1 rounded hover:bg-secondary/80 text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <Edit2 className="w-3 h-3"/>
              </span>
              <span
                role="button"
                title="Delete"
                onClick={e => { e.stopPropagation(); setConfirmDeleteId(c.id); }}
                className="p-1 rounded hover:bg-red-500/20 text-muted-foreground hover:text-red-400 cursor-pointer"
              >
                <Trash2 className="w-3 h-3"/>
              </span>
            </div>
          </button>
        )}
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--sidebar)" }}>

      {/* ── Logo + header actions ── */}
      <div className="h-14 flex items-center gap-2.5 px-3 border-b flex-shrink-0" style={{ borderColor: "var(--sidebar-border)" }}>
        <div className="w-8 h-8 rounded-lg overflow-hidden flex-shrink-0"
          style={{ border: "1px solid rgba(212,160,23,0.4)" }}>
          <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
        </div>
        <span className="text-sm font-bold tracking-wide text-foreground flex-1 min-w-0 truncate">Vajra OT</span>
        {/* New chat icon button in header */}
        <button onClick={onNewChat}
          title="New chat"
          className="p-1.5 rounded-lg hover:bg-secondary/70 text-muted-foreground hover:text-foreground transition-colors flex-shrink-0">
          <Edit2 className="w-4 h-4"/>
        </button>
        {onMobileClose && (
          <button onClick={onMobileClose} className="p-1.5 rounded-lg hover:bg-secondary/60 text-muted-foreground transition-colors flex-shrink-0">
            <X className="w-4 h-4"/>
          </button>
        )}
      </div>

      {/* ── Scrollable content ── */}
      <div className="flex-1 overflow-y-auto px-2 py-3 space-y-5">

        {/* Home Dashboard — above New Chat */}
        <div>
          <button
            onClick={() => { onNavigate("dashboard"); onMobileClose?.(); }}
            className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-semibold transition-all"
            style={currentPage === "dashboard" ? {
              background: "rgba(59,130,246,0.13)",
              border: "1px solid rgba(59,130,246,0.28)",
              color: "var(--primary)",
            } : {
              background: "var(--secondary)",
              border: "1px solid var(--border)",
              color: "var(--foreground)",
            }}>
            <Gauge className="w-4 h-4 flex-shrink-0"/>
            Home Dashboard
          </button>
        </div>

        {/* New Chat + Search */}
        <div className="space-y-1.5">
          <button onClick={onNewChat}
            className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-semibold bg-primary text-primary-foreground hover:opacity-90 transition-opacity shadow-sm">
            <Plus className="w-4 h-4 flex-shrink-0"/>New Chat
          </button>
          {/* Search box */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground pointer-events-none"/>
            <input
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search chats…"
              className="w-full pl-8 pr-3 py-2 text-sm bg-secondary/60 border border-border rounded-lg outline-none placeholder:text-muted-foreground focus:border-primary/40 transition-colors"
            />
          </div>
        </div>

        {/* ── OT Assessment Suite ── */}
        <div>
          <SectionLabel>OT Assessment Suite</SectionLabel>
          <div className="space-y-0.5">
            {NAV_ITEMS.map(item => {
              const active = currentPage === item.page;
              const Icon   = item.icon;
              return (
                <button key={item.id}
                  onClick={() => { onNavigate(item.page); onMobileClose?.(); }}
                  className="w-full flex items-center gap-2.5 py-2 rounded-lg text-sm transition-all"
                  style={active ? {
                    background:   "rgba(59,130,246,0.13)",
                    borderLeft:   "2px solid #3B82F6",
                    paddingLeft:  "10px",
                    paddingRight: "12px",
                  } : { paddingLeft: "12px", paddingRight: "12px" }}>
                  <Icon className={`w-4 h-4 flex-shrink-0 ${active ? "text-blue-400" : "text-muted-foreground"}`}/>
                  <span className={`truncate ${active ? "font-semibold text-foreground" : "text-muted-foreground hover:text-foreground"} transition-colors`}>
                    {item.label}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* ── Pinned chats ── */}
        {filteredPinned.length > 0 && (
          <div>
            <SectionLabel><Pin className="w-3 h-3 inline-block mr-1 mb-0.5"/>Pinned</SectionLabel>
            <div className="space-y-0.5">
              {filteredPinned.map(c => <ConvRow key={c.id} c={c}/>)}
            </div>
          </div>
        )}

        {/* ── Recent chats ── */}
        {recent.length > 0 ? (
          <div>
            <SectionLabel>Recent</SectionLabel>
            <div className="space-y-0.5">
              {recent.map(c => <ConvRow key={c.id} c={c}/>)}
            </div>
          </div>
        ) : (
          allConvs.length === 0 && (
            <div className="px-3 py-4 text-center">
              <MessageSquare className="w-7 h-7 text-muted-foreground/30 mx-auto mb-2"/>
              <p className="text-[12px] text-muted-foreground/60">No saved chats yet.</p>
              <p className="text-[11px] text-muted-foreground/40 mt-1">Start a new chat to begin.</p>
            </div>
          )
        )}

        {/* ── Target Environment ── */}
        <div>
          <SectionLabel>Target Environment</SectionLabel>
          <div className="px-2 space-y-2.5">
            <p className="text-[13px] font-medium text-foreground">{TARGET_ENV.name}</p>
            <div className="space-y-1.5">
              {TARGET_ENV.fields.map(f => (
                <div key={f.key} className="flex items-center justify-between">
                  <span className="text-[12px] text-muted-foreground">{f.key}:</span>
                  <span className="text-[12px] font-mono text-foreground/75" style={{ fontFamily: "JetBrains Mono,monospace" }}>{f.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>

      {/* ── Footer ── */}
      <div className="border-t px-3 py-2.5 space-y-0.5 flex-shrink-0" style={{ borderColor: "var(--sidebar-border)" }}>
        <button onClick={onToggleTheme}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm hover:bg-secondary/60 text-muted-foreground hover:text-foreground transition-colors">
          {isDark ? <Sun className="w-4 h-4"/> : <Moon className="w-4 h-4"/>}
          <span>{isDark ? "Light Mode" : "Dark Mode"}</span>
        </button>
        <button className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm hover:bg-secondary/60 text-muted-foreground hover:text-foreground transition-colors">
          <Settings className="w-4 h-4"/>Settings
        </button>
        <button className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm hover:bg-secondary/60 text-muted-foreground hover:text-foreground transition-colors">
          <HelpCircle className="w-4 h-4"/>Help & Support
        </button>
      </div>
    </div>
  );
}

// ─── Welcome / Empty Chat State ───────────────────────────────────────────────

function WelcomeState({ onSend }: { onSend: (q: string, t: ResponseType) => void }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center px-6 py-10 overflow-y-auto">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}
        className="w-full max-w-xl flex flex-col items-center text-center gap-7">

        {/* Actual Vajra OT logo */}
        <motion.div animate={{ scale: [1, 1.04, 1] }} transition={{ duration: 3.5, repeat: Infinity, ease: "easeInOut" }}
          className="w-32 h-32 rounded-2xl overflow-hidden"
          style={{ border: "2px solid rgba(212,160,23,0.45)", boxShadow: "0 0 60px rgba(212,160,23,0.25)" }}>
          <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
        </motion.div>

        {/* Titles */}
        <div className="space-y-3">
          <h1 className="text-2xl font-bold text-foreground tracking-tight">Vajra OT Security Analyst</h1>
          <p className="text-base text-muted-foreground leading-relaxed max-w-md">
            Industrial Control Systems (ICS/SCADA) threat assessment and vulnerability analysis platform.
          </p>
          <p className="text-sm text-muted-foreground/70 leading-relaxed max-w-md">
            Specialized in OT protocol reconnaissance, asset profiling, risk prioritization, and operational-safety-aware remediation planning.
          </p>
        </div>

        {/* Capability card — dark card with checkmarks like reference */}
        <div className="w-full rounded-xl border border-border bg-card px-5 py-4 flex flex-wrap items-center justify-center gap-x-5 gap-y-2.5">
          {["Passive & authorized active reconnaissance", "Zero-impact protocol analysis", "Risk-ranked remediation"].map(cap => (
            <span key={cap} className="flex items-center gap-1.5 text-sm text-muted-foreground">
              <Check className="w-3.5 h-3.5 text-green-400 flex-shrink-0"/>{cap}
            </span>
          ))}
        </div>

        {/* Suggestion chips */}
        <div className="flex flex-wrap justify-center gap-2.5 w-full">
          {SUGGESTION_PROMPTS.map(({ icon: Icon, label, type, query }) => (
            <motion.button key={label} whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}
              onClick={() => onSend(query, type)}
              className="flex items-center gap-2 px-4 py-2.5 rounded-full text-sm font-medium border border-border bg-card hover:border-primary/50 hover:bg-primary/5 transition-all text-foreground/80 hover:text-foreground">
              <Icon className="w-3.5 h-3.5 text-primary flex-shrink-0"/>{label}
            </motion.button>
          ))}
        </div>
      </motion.div>
    </div>
  );
}

// ─── Asset Topology Page ──────────────────────────────────────────────────────

function TopologyPage({ assets, viewMode }: { assets?: any[]; viewMode: "live" | "default" }) {
  const items = viewMode === "default" ? [] : (assets || []);

  if (viewMode === "live" && items.length === 0) {
    return (
      <div className="flex-1 overflow-y-auto p-6 flex flex-col items-center justify-center text-center">
        <div className="max-w-md space-y-4">
          <div className="w-16 h-16 rounded-full bg-blue-500/10 flex items-center justify-center mx-auto border border-blue-500/20">
            <Share2 className="w-8 h-8 text-blue-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-foreground">Live Topology Not Mapped</h3>
            <p className="text-sm text-muted-foreground mt-1.5 leading-normal">
              No live active assets have been scanned. Switch the dashboard to **Demo Preview** to see the benchmark layout, or start a threat assessment in the **Threat Assessment Chat**.
            </p>
          </div>
        </div>
      </div>
    );
  }
  
  // Group assets into zones dynamically
  const zones = [
    { zone: "OT-ZONE-A", label: "Field Control Zone",  color: "#EF4444", devices: [] as string[] },
    { zone: "OT-ZONE-B", label: "Supervision Zone",    color: "#F97316", devices: [] as string[] },
    { zone: "OT-ZONE-C", label: "Process Zone",        color: "#EAB308", devices: [] as string[] },
    { zone: "DMZ",        label: "Demilitarised Zone",  color: "#3B82F6", devices: [] as string[] },
  ];

  if (viewMode === "default" || items.length === 0) {
    zones[0].devices = ["SIMATIC S7-1500 PLC (Active)", "ControlLogix 5580 (Active)", "SEL 751 Feeder Relay (Active)"];
    zones[1].devices = ["SIMATIC HMI KTP900 (Active)"];
    zones[2].devices = ["DeltaV DCS Controller (Offline)"];
    zones[3].devices = ["PI Data Historian (Active)"];
  } else {
    items.forEach(a => {
      const type = (a.device_type || a.vendor || "").toLowerCase();
      const role = (a.functional_role || a.hostname || "").toLowerCase();
      const name = a.hostname || a.id;
      const isOff = a.status === "inactive" || a.status === "offline";
      const statusLabel = isOff ? "Offline" : "Active";
      const label = `${a.vendor || ""} ${a.model || ""} (${name}) [${statusLabel}]`.trim();
      
      if (type.includes("hmi") || role.includes("hmi") || role.includes("safety")) {
        zones[1].devices.push(label);
      } else if (type.includes("dcs") || role.includes("dcs") || role.includes("conveyor")) {
        zones[2].devices.push(label);
      } else if (type.includes("historian") || type.includes("scada") || type.includes("server") || type.includes("honeypot") || role.includes("deception")) {
        zones[3].devices.push(label);
      } else {
        zones[0].devices.push(label);
      }
    });
  }

  const deviceCount = viewMode === "default" ? 6 : items.length;
  const offlineCount = viewMode === "default" ? 1 : items.filter(a => a.status === "inactive" || a.status === "offline").length;
  const onlineCount = deviceCount - offlineCount;

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-4xl mx-auto space-y-5">
        <div>
          <h2 className="text-lg font-bold text-foreground">Asset Topology</h2>
          <p className="text-sm text-muted-foreground mt-1">Network zone map · ICS Test Environment · {deviceCount} devices across {zones.length} zones</p>
        </div>
        {/* Summary stats */}
        <div className="grid grid-cols-4 gap-3">
          {[{l:"Total Devices",n:deviceCount,c:"#3B82F6"},{l:"Online",n:onlineCount,c:"#10B981"},{l:"Offline",n:offlineCount,c:"#EF4444"},{l:"Zones",n:4,c:"#8B5CF6"}].map(s => (
            <div key={s.l} className="bg-card border border-border rounded-xl p-4 text-center">
              <p className="text-2xl font-bold" style={{ color: s.c, fontFamily: "JetBrains Mono,monospace" }}>{s.n}</p>
              <p className="text-[11px] text-muted-foreground mt-1">{s.l}</p>
            </div>
          ))}
        </div>
        {/* Zone cards */}
        {zones.map((z, i) => (
          <motion.div key={z.zone} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.07 }}
            className="bg-card border border-border rounded-xl p-5 space-y-3">
            <div className="flex items-center gap-3">
              <span className="w-3 h-3 rounded-full flex-shrink-0" style={{ background: z.color }}/>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-bold font-mono text-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{z.zone}</p>
                <p className="text-[12px] text-muted-foreground">{z.label}</p>
              </div>
              <span className="text-[11px] px-2.5 py-1 rounded-lg bg-secondary text-muted-foreground border border-border">{z.devices.length} device{z.devices.length !== 1 ? "s" : ""}</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {z.devices.map(d => {
                const isOff = d.includes("[Offline]") || d.includes("Offline");
                return (
                  <span key={d} className={`text-[12px] px-3 py-1.5 rounded-lg border flex items-center gap-2 ${
                    isOff ? "bg-red-500/5 border-red-500/20 text-red-400" : "bg-background border-border text-foreground/80"
                  }`}>
                    <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${isOff ? "bg-red-500 animate-pulse" : "bg-green-400"}`} />
                    {d}
                  </span>
                );
              })}
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

// ─── Vulnerability Database Page ──────────────────────────────────────────────

function VulnDbPage({ findings, assets, viewMode }: { findings?: any[]; assets?: any[]; viewMode: "live" | "default" }) {
  const items = viewMode === "default" ? [] : (findings || []);
  const assetsMap = new Map((assets || []).map(a => [a.id, a]));

  if (viewMode === "live" && (assets || []).length === 0) {
    return (
      <div className="flex-1 overflow-y-auto p-6 flex flex-col items-center justify-center text-center">
        <div className="max-w-md space-y-4">
          <div className="w-16 h-16 rounded-full bg-red-500/10 flex items-center justify-center mx-auto border border-red-500/20">
            <Database className="w-8 h-8 text-red-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-foreground">Live Vulnerability Database Empty</h3>
            <p className="text-sm text-muted-foreground mt-1.5 leading-normal">
              No live scanned vulnerabilities found. Switch the view mode to **Demo Preview** to see the benchmark threats list, or run a threat assessment in the **Threat Assessment Chat**.
            </p>
          </div>
        </div>
      </div>
    );
  }

  const getSummary = () => {
    if (viewMode === "default" || items.length === 0) {
      return [
        { label: "Critical", count: 3, color: "#EF4444" }, { label: "High",   count: 7,  color: "#F97316" },
        { label: "Medium",   count: 12, color: "#EAB308" }, { label: "Low",    count: 8,  color: "#3B82F6" },
      ];
    }
    return [
      { label: "Critical", count: items.filter(f => f.severity === "Critical").length, color: "#EF4444" },
      { label: "High",     count: items.filter(f => f.severity === "High").length,     color: "#F97316" },
      { label: "Medium",   count: items.filter(f => f.severity === "Medium").length,   color: "#EAB308" },
      { label: "Low",      count: items.filter(f => f.severity === "Low").length,      color: "#3B82F6" },
    ];
  };

  const mappedFindings = (viewMode === "default" || items.length === 0) ? VULNS : items.map(f => {
    const asset = assetsMap.get(f.asset_id);
    const assetName = asset ? (asset.hostname || asset.id) : f.asset_id;
    const assetVendorModel = asset ? `${asset.vendor} ${asset.model}` : "Unknown Device";
    return {
      cve: f.cve || "N/A",
      sev: (f.severity || "medium").toLowerCase(),
      cvss: f.cvss_score || (f.severity === "Critical" ? 9.8 : f.severity === "High" ? 8.2 : 5.0),
      device: `${assetName} (${assetVendorModel})`,
      title: f.title,
      desc: f.description,
      eta: f.estimated_fix_hours ? f.estimated_fix_hours + "h" : "4h"
    };
  });

  const summary = getSummary();
  const count = (viewMode === "default" || items.length === 0) ? 30 : items.length;

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-lg font-bold text-foreground">Vulnerability Database</h2>
            <p className="text-sm text-muted-foreground mt-1">{count} findings · ICS Test Environment</p>
          </div>
        </div>
        <div className="grid grid-cols-4 gap-3">
          {summary.map(s => (
            <div key={s.label} className="bg-card border border-border rounded-xl p-4 text-center">
              <p className="text-2xl font-bold" style={{ color: s.color, fontFamily: "JetBrains Mono,monospace" }}>{s.count}</p>
              <p className="text-[11px] text-muted-foreground mt-1">{s.label}</p>
            </div>
          ))}
        </div>
        <div className="space-y-2">
          {mappedFindings.map((v, i) => (
            <motion.div key={v.cve + i} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.06 }}
              className={`bg-card border rounded-xl p-4 space-y-2 ${v.sev === "critical" ? "border-red-500/30" : v.sev === "high" ? "border-orange-500/25" : "border-border"}`}>
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className={`text-[11px] px-2 py-0.5 rounded-md border font-semibold ${sevBadge(v.sev)}`}>{v.sev.toUpperCase()}</span>
                  <span className="text-[11px] font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{v.cve}</span>
                  <span className="text-[11px] px-2 py-0.5 rounded-md bg-secondary border border-border font-mono text-muted-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>CVSS {v.cvss}</span>
                </div>
                <span className="text-[11px] font-mono text-primary flex-shrink-0" style={{ fontFamily: "JetBrains Mono,monospace" }}>Fix: {v.eta}</span>
              </div>
              <p className="text-sm font-semibold text-foreground">{v.title}</p>
              <p className="text-[12px] text-muted-foreground leading-relaxed">{v.desc}</p>
              <p className="text-[11px] text-muted-foreground pt-1 border-t border-border">
                Device: <span className="font-mono text-foreground" style={{ fontFamily: "JetBrains Mono,monospace" }}>{v.device}</span>
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Network Topology Graph ───────────────────────────────────────────────────

const TOPO_NODES = [
  { id: "internet",  label: "Internet",     sub: "External WAN",  x: 350, y: 44,  r: 22, color: "#64748B", type: "cloud"    },
  { id: "fw",        label: "Firewall",      sub: "Palo Alto",     x: 350, y: 138, r: 26, color: "#3B82F6", type: "firewall" },
  { id: "otswitch",  label: "OT Core",       sub: "Switch L2",     x: 195, y: 255, r: 22, color: "#F97316", type: "switch"   },
  { id: "dmzswitch", label: "DMZ Switch",    sub: "Layer 3",       x: 505, y: 255, r: 22, color: "#8B5CF6", type: "switch"   },
  { id: "plc1",      label: "S7-1500 PLC",   sub: "CRITICAL",      x: 88,  y: 375, r: 19, color: "#EF4444", type: "plc"      },
  { id: "plc2",      label: "ControlLogix",  sub: "HIGH",          x: 195, y: 385, r: 19, color: "#F97316", type: "plc"      },
  { id: "relay",     label: "SEL 751",       sub: "CRITICAL",      x: 88,  y: 462, r: 17, color: "#EF4444", type: "relay"    },
  { id: "hmi",       label: "HMI KTP900",    sub: "MEDIUM",        x: 315, y: 375, r: 19, color: "#EAB308", type: "hmi"      },
  { id: "dcs",       label: "DeltaV DCS",    sub: "HIGH",          x: 315, y: 458, r: 17, color: "#F97316", type: "dcs"      },
  { id: "historian", label: "PI Historian",  sub: "HIGH",          x: 505, y: 375, r: 19, color: "#F97316", type: "server"   },
];

const TOPO_EDGES = [
  { from: "internet",  to: "fw",        color: "#64748B", label: "HTTPS"       },
  { from: "fw",        to: "otswitch",  color: "#F97316", label: "S7Comm"      },
  { from: "fw",        to: "dmzswitch", color: "#8B5CF6", label: "OPC-UA"      },
  { from: "otswitch",  to: "plc1",      color: "#EF4444", label: "S7Comm"      },
  { from: "otswitch",  to: "plc2",      color: "#F97316", label: "EtherNet/IP" },
  { from: "otswitch",  to: "relay",     color: "#EF4444", label: "DNP3"        },
  { from: "otswitch",  to: "hmi",       color: "#EAB308", label: "Modbus/TCP"  },
  { from: "otswitch",  to: "dcs",       color: "#EAB308", label: "PROFINET"    },
  { from: "dmzswitch", to: "historian", color: "#8B5CF6", label: "OPC-UA"      },
];

const TOPO_ZONES = [
  { label: "OT-ZONE-A",  x: 44,  y: 340, w: 208, h: 148, color: "#EF4444" },
  { label: "OT-ZONE-B",  x: 268, y: 340, w: 106, h: 80,  color: "#EAB308" },
  { label: "OT-ZONE-C",  x: 268, y: 428, w: 106, h: 58,  color: "#F97316" },
  { label: "DMZ",         x: 458, y: 222, w: 120, h: 172, color: "#8B5CF6" },
];

const NODE_ICONS: Record<string, string> = {
  cloud: "WAN", firewall: "FW", switch: "SW", plc: "PLC",
  relay: "RTU", hmi: "HMI", dcs: "DCS", server: "SRV",
};

function NetworkTopologyGraph({ isDark, assets }: { isDark: boolean; assets?: any[] }) {
  const [hovered, setHovered] = useState<string | null>(null);
  const nodeFill   = isDark ? "#101C2E" : "#FFFFFF";
  const labelFill  = isDark ? "#CBD5E1" : "#334155";
  const subFill    = isDark ? "#475569" : "#94A3B8";
  const gridStroke = isDark ? "rgba(59,130,246,0.07)" : "rgba(59,130,246,0.09)";

  if (!assets || assets.length === 0) {
    return (
      <div className="w-full rounded-2xl border border-border overflow-hidden bg-card shadow-sm">
        <div className="px-5 py-3.5 border-b border-border">
          <p className="text-sm font-semibold text-foreground">Live Network Topology</p>
        </div>
        <div className="flex flex-col items-center justify-center p-14 text-center space-y-4">
          <div className="w-12 h-12 rounded-full bg-blue-500/10 flex items-center justify-center border border-blue-500/20">
            <Network className="w-6 h-6 text-blue-400" />
          </div>
          <div className="max-w-xs">
            <p className="text-sm font-semibold text-foreground">No Assets Mapped</p>
            <p className="text-[12px] text-muted-foreground mt-1 leading-normal">
              Initiate a discovery scan from the chat console to dynamically construct and map the industrial network topology.
            </p>
          </div>
        </div>
      </div>
    );
  }

  function getNode(id: string) { return TOPO_NODES.find(n => n.id === id)!; }

  const nodes = TOPO_NODES.map(n => {
    // Attempt to match asset to topology node using hostname OR vendor
    let matchedAsset = null;
    if (n.id === "plc1") {
      matchedAsset = assets.find(a => (a.hostname || "").toLowerCase().includes("conveyor") || (a.vendor || "") === "Siemens");
    } else if (n.id === "plc2") {
      matchedAsset = assets.find(a => (a.hostname || "").toLowerCase().includes("packaging") || (a.vendor || "") === "Schneider Electric");
    } else if (n.id === "relay") {
      matchedAsset = assets.find(a => (a.hostname || "").toLowerCase().includes("assembly") || (a.vendor || "") === "WAGO");
    } else if (n.id === "hmi") {
      matchedAsset = assets.find(a => (a.hostname || "").toLowerCase().includes("safety") || (a.vendor || "") === "Raspberry Pi");
    } else if (n.id === "dcs") {
      matchedAsset = assets.find(a => (a.hostname || "").toLowerCase().includes("honeypot") || (a.vendor || "") === "Conpot");
    }
    
    if (matchedAsset) {
      const isOffline = matchedAsset.status === "inactive" || matchedAsset.status === "offline";
      
      // Primary label: always the scanned hostname (consistent with sim lab)
      const label = matchedAsset.hostname || matchedAsset.name || n.label;
      
      // Sub-label: show model/vendor if enriched, else show IP or criticality
      const enrichedSub = matchedAsset.model
        ? `${matchedAsset.vendor ? matchedAsset.vendor.split(" ")[0] + " " : ""}${matchedAsset.model.split(" ").slice(0, 2).join(" ")}`
        : (matchedAsset.ip || null);
      
      // Derive criticality color even from Step 1 (before enrichment)
      const crit = matchedAsset.criticality || (() => {
        const h = (matchedAsset.hostname || "").toLowerCase();
        if (h.includes("safety")) return "Critical";
        if (h.includes("conveyor") || h.includes("assembly")) return "High";
        if (h.includes("packaging")) return "Medium";
        return "Low";
      })();
      
      const critColor: Record<string, string> = {
        "Critical": "#EF4444", "High": "#F97316", "Medium": "#EAB308", "Low": "#10B981"
      };
      
      return {
        ...n,
        label,
        sub: isOffline ? "OFFLINE" : (enrichedSub || (matchedAsset.ip ? matchedAsset.ip : crit.toUpperCase())),
        color: isOffline ? "#64748B" : (critColor[crit] || n.color),
        isOffline,
        matched: true
      };
    }
    return n;
  });

  // Only show infrastructure and matched active/scanned device nodes
  const visibleNodes = nodes.filter(n => {
    if (["internet", "fw", "otswitch", "dmzswitch"].includes(n.id)) return true;
    return (n as any).matched === true;
  });

  // Only show edges when both ends are actively mapped
  const visibleEdges = TOPO_EDGES.filter(e => {
    const hasFrom = visibleNodes.some(n => n.id === e.from);
    const hasTo = visibleNodes.some(n => n.id === e.to);
    return hasFrom && hasTo;
  });

  return (
    <div className="w-full rounded-2xl border border-border overflow-hidden bg-card shadow-sm">
      <div className="px-5 py-3.5 border-b border-border flex items-center justify-between flex-wrap gap-3">
        <div>
          <p className="text-sm font-semibold text-foreground">Live Network Topology</p>
          <p className="text-[11px] text-muted-foreground mt-0.5">ICS Test Environment · {visibleNodes.length} nodes · {TOPO_ZONES.length} zones</p>
        </div>
        <div className="flex items-center gap-3 flex-wrap">
          {[["Critical","#EF4444"],["High","#F97316"],["Medium","#EAB308"],["Secure","#3B82F6"],["Offline","#64748B"]].map(([l,c]) => (
            <span key={l} className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
              <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: c }}/>
              {l}
            </span>
          ))}
        </div>
      </div>
      <div className="relative w-full" style={{ paddingBottom: "73%" }}>
        <svg className="absolute inset-0 w-full h-full" viewBox="0 0 700 510"
          style={{ fontFamily: "Inter, sans-serif" }}>

          {/* Grid lines */}
          <defs>
            <pattern id="tgrid" width="35" height="35" patternUnits="userSpaceOnUse">
              <path d="M 35 0 L 0 0 0 35" fill="none" stroke={gridStroke} strokeWidth="0.8"/>
            </pattern>
            {visibleEdges.map((e, i) => {
              const f = TOPO_NODES.find(n => n.id === e.from);
              const t = TOPO_NODES.find(n => n.id === e.to);
              if (!f || !t || f.x == null || f.y == null || t.x == null || t.y == null) return null;
              return (
                <linearGradient key={i} id={`eg${i}`} x1={f.x} y1={f.y} x2={t.x} y2={t.y} gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stopColor={f.color} stopOpacity="0.5"/>
                  <stop offset="100%" stopColor={t.color} stopOpacity="0.5"/>
                </linearGradient>
              );
            })}
          </defs>
          <rect width="700" height="510" fill="url(#tgrid)"/>

          {/* Zone regions */}
          {TOPO_ZONES.map(z => (
            <g key={z.label}>
              <rect x={z.x} y={z.y} width={z.w} height={z.h} rx="10"
                fill={z.color} fillOpacity="0.05"
                stroke={z.color} strokeOpacity="0.22" strokeWidth="1.2" strokeDasharray="5 3"/>
              <text x={z.x+8} y={z.y+15} fill={z.color} fillOpacity="0.65"
                fontSize="8" fontWeight="700" letterSpacing="0.1em">{z.label}</text>
            </g>
          ))}

          {/* Edges */}
          {visibleEdges.map((e, i) => {
            const f = TOPO_NODES.find(n => n.id === e.from);
            const t = TOPO_NODES.find(n => n.id === e.to);
            if (!f || !t || f.x == null || f.y == null || t.x == null || t.y == null) return null;
            const isHov = hovered === e.from || hovered === e.to;
            const mx = (f.x + t.x) / 2; const my = (f.y + t.y) / 2;
            return (
              <g key={i}>
                <line x1={f.x} y1={f.y} x2={t.x} y2={t.y}
                  stroke={`url(#eg${i})`}
                  strokeWidth={isHov ? 2.2 : 1.4}
                  strokeOpacity={isHov ? 0.9 : 0.35}/>
                {isHov && (
                  <text x={mx} y={my - 5} textAnchor="middle" fontSize="7.5"
                    fill={e.color} fillOpacity="0.9" fontWeight="600">{e.label}</text>
                )}
              </g>
            );
          })}

          {/* Flow particles along edges */}
          {visibleEdges.map((e, i) => {
            const f = TOPO_NODES.find(n => n.id === e.from);
            const t = TOPO_NODES.find(n => n.id === e.to);
            if (!f || !t || f.x == null || f.y == null || t.x == null || t.y == null) return null;
            return (
              <motion.circle key={`fp${i}`} cx={f.x} cy={f.y} r={3.2} fill={e.color} fillOpacity={0.75}
                animate={{ cx: [f.x, t.x, t.x], cy: [f.y, t.y, t.y], opacity: [0, 0.9, 0] }}
                transition={{ duration: 2.8, repeat: Infinity, delay: i * 0.42, ease: "easeInOut" }}/>
            );
          })}

          {/* Nodes */}
          {visibleNodes.map(n => {
            if (n.x == null || n.y == null || n.r == null) return null;
            const isHov = hovered === n.id;
            return (
              <g key={n.id} style={{ cursor: "pointer" }}
                onMouseEnter={() => setHovered(n.id)}
                onMouseLeave={() => setHovered(null)}>
                {/* Pulse ring */}
                {n.type !== "cloud" && !n.isOffline && (
                  <motion.circle cx={n.x} cy={n.y} r={n.r}
                    fill="none" stroke={n.color} strokeWidth="1.5"
                    animate={{ r: [n.r, n.r + 11, n.r + 11], opacity: [0.6, 0, 0] }}
                    transition={{ duration: 2.8, repeat: Infinity, delay: TOPO_NODES.indexOf(n) * 0.3 }}/>
                )}
                {/* Hover glow */}
                {isHov && <circle cx={n.x} cy={n.y} r={n.r + 9}
                  fill={n.color} fillOpacity="0.1" stroke={n.color} strokeOpacity="0.3" strokeWidth="1"/>}
                {/* Body */}
                <circle cx={n.x} cy={n.y} r={n.r}
                  fill={nodeFill} stroke={n.color}
                  strokeWidth={isHov ? 2.5 : 1.8} strokeOpacity={isHov ? 1 : 0.7}/>
                {/* Icon label */}
                <text x={n.x} y={n.y + 1} textAnchor="middle" dominantBaseline="middle"
                  fontSize={n.r > 22 ? "8.5" : "7.5"} fontWeight="800"
                  fill={n.color} fillOpacity="0.95" letterSpacing="0.04em">
                  {NODE_ICONS[n.type] ?? "OT"}
                </text>
                {/* Device name */}
                <text x={n.x} y={n.y + n.r + 13} textAnchor="middle"
                  fontSize="8.5" fontWeight="600" fill={labelFill}>{n.label}</text>
                {/* Sub label */}
                <text x={n.x} y={n.y + n.r + 24} textAnchor="middle"
                  fontSize="7" fill={n.color} fillOpacity="0.7">{n.sub}</text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

// ─── Dashboard Page ───────────────────────────────────────────────────────────

function DashboardPage({ 
  isDark, discoveredDevices, enrichedAssets, vulnerabilities, viewMode, setViewMode
}: { 
  isDark: boolean; 
  discoveredDevices?: any[]; 
  enrichedAssets?: any[]; 
  vulnerabilities?: any[];
  viewMode: "live" | "default";
  setViewMode: (v: "live" | "default") => void;
}) {
  const showDemo = viewMode === "default";

  const assetCount = (!showDemo && discoveredDevices && discoveredDevices.length > 0) ? discoveredDevices.length : (showDemo ? 47 : 0);
  const vulnCount = (!showDemo && vulnerabilities && vulnerabilities.length > 0) ? vulnerabilities.length : (showDemo ? 30 : 0);
  const criticalCount = (!showDemo && vulnerabilities && vulnerabilities.length > 0) ? vulnerabilities.filter(f => f.severity === "Critical").length : (showDemo ? 3 : 0);

  const getProtoCount = () => {
    if (showDemo) return 8;
    if (!enrichedAssets || enrichedAssets.length === 0) return 0;
    return Array.from(new Set(enrichedAssets.flatMap(a => a.protocols || []))).length;
  };

  const kpis = [
    { label: "Total Assets",   value: assetCount.toString(),  delta: (!showDemo && discoveredDevices && discoveredDevices.length > 0) ? "Live scan" : (showDemo ? "+3 today" : "0 scan"),  color: "#3B82F6", icon: Cpu       },
    { label: "Vulnerabilities",value: vulnCount.toString(),  delta: (!showDemo && vulnerabilities && vulnerabilities.length > 0) ? `${criticalCount} critical` : (showDemo ? "3 critical" : "0 alerts"), color: "#EF4444", icon: ShieldAlert},
    { label: "Active Protocols",value: getProtoCount().toString(),  delta: (!showDemo && enrichedAssets && enrichedAssets.length > 0) ? "Parsed" : (showDemo ? "6 insecure" : "0 parsed"), color: "#F97316", icon: WifiIcon  },
    { label: "Network Zones",  value: showDemo || (discoveredDevices && discoveredDevices.length > 0) ? "4" : "0",   delta: (showDemo || (discoveredDevices && discoveredDevices.length > 0)) ? "All online" : "Offline", color: "#10B981", icon: Network   },
  ];

  const getAlerts = () => {
    if (showDemo) return alerts;
    if (!vulnerabilities || vulnerabilities.length === 0) return [];
    return vulnerabilities.map(v => {
      return {
        sev: (v.severity || "medium").toLowerCase(),
        msg: `${v.cve || "CVE-2026-LIVE"} — ${v.title}`,
        time: "Just now"
      };
    });
  };

  const getProtocolRisk = () => {
    if (showDemo) return protocolRisk;
    if (!enrichedAssets || enrichedAssets.length === 0) return [];
    
    const protocolMap: Record<string, any> = {};
    enrichedAssets.forEach(a => {
      const protos = a.protocols || (a.ports ? [a.ports.join(", ")] : []);
      protos.forEach((p: string) => {
        if (!protocolMap[p]) {
          protocolMap[p] = { name: p, count: 0 };
        }
        protocolMap[p].count += 1;
      });
    });

    return Object.keys(protocolMap).map(p => {
      const risk = p.includes("Modbus") || p.includes("S7") ? "critical" : p.includes("SNMP") ? "medium" : "low";
      const pct = risk === "critical" ? 88 : risk === "high" ? 74 : risk === "medium" ? 48 : 18;
      return {
        name: p,
        risk: risk,
        pct: pct
      };
    });
  };

  const alerts = [
    { sev: "critical", msg: "CVE-2023-44193 — RCE on S7-1500 PLC",        time: "2m ago"  },
    { sev: "critical", msg: "Unauthenticated Modbus write on port 502",    time: "8m ago"  },
    { sev: "high",     msg: "InTouch path traversal — HMI Server",         time: "34m ago" },
    { sev: "high",     msg: "MQTT broker transmitting credentials in clear",time: "1h ago"  },
    { sev: "medium",   msg: "DNP3 basic auth — SEL 751 Feeder Relay",      time: "2h ago"  },
  ];

  const protocolRisk = [
    { name: "S7Comm",      risk: "critical", pct: 92 },
    { name: "Modbus/TCP",  risk: "critical", pct: 88 },
    { name: "MQTT",        risk: "high",     pct: 74 },
    { name: "EtherNet/IP", risk: "medium",   pct: 55 },
    { name: "DNP3",        risk: "medium",   pct: 48 },
    { name: "OPC-UA",      risk: "low",      pct: 18 },
  ];

  const riskColor: Record<string, string> = {
    critical: "#EF4444", high: "#F97316", medium: "#EAB308", low: "#10B981",
  };

  const displayAlerts = getAlerts();
  const displayProtocolRisk = getProtocolRisk();

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="max-w-6xl mx-auto px-6 py-6 space-y-6">

        {/* Header */}
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <h2 className="text-xl font-bold text-foreground tracking-tight">Security Overview</h2>
            <p className="text-sm text-muted-foreground mt-1">ICS Test Environment · {(!showDemo && vulnerabilities && vulnerabilities.length > 0) ? "Scan complete" : (showDemo ? "Demo preview" : "Real-time monitor")} · {new Date().toLocaleDateString("en-GB", { weekday:"long", day:"numeric", month:"long" })}</p>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex bg-secondary p-1 rounded-xl border border-border shadow-inner">
              <button 
                onClick={() => setViewMode("live")}
                className={`text-[12px] px-3.5 py-1.5 rounded-lg font-bold transition-all flex items-center gap-2 ${viewMode === "live" ? "bg-background text-foreground shadow" : "text-muted-foreground hover:text-foreground"}`}>
                <span className={`w-1.5 h-1.5 rounded-full inline-block ${viewMode === "live" ? "bg-green-500 animate-pulse" : "bg-muted-foreground"}`}/>Live Data
              </button>
              <button 
                onClick={() => setViewMode("default")}
                className={`text-[12px] px-3.5 py-1.5 rounded-lg font-bold transition-all flex items-center gap-2 ${viewMode === "default" ? "bg-background text-foreground shadow" : "text-muted-foreground hover:text-foreground"}`}>
                <span className={`w-1.5 h-1.5 rounded-full inline-block ${viewMode === "default" ? "bg-blue-500" : "bg-muted-foreground"}`}/>Demo Preview
              </button>
            </div>
            {criticalCount > 0 && (
              <span className="flex items-center gap-1.5 text-[12px] px-3 py-1.5 rounded-full bg-red-500/10 text-red-500 border border-red-500/25 font-bold">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500"/>{criticalCount} Critical
              </span>
            )}
          </div>
        </div>

        {/* KPI cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {kpis.map((k, i) => {
            const Icon = k.icon;
            return (
              <motion.div key={k.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06 }}
                className="bg-card border border-border rounded-2xl p-5 space-y-3 hover:shadow-md transition-shadow">
                <div className="flex items-center justify-between">
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center"
                    style={{ background: `${k.color}15`, border: `1px solid ${k.color}30` }}>
                    <Icon className="w-4 h-4" style={{ color: k.color }}/>
                  </div>
                  <span className="text-[11px] text-muted-foreground px-2 py-0.5 rounded-full bg-secondary border border-border">{k.delta}</span>
                </div>
                <div>
                  <p className="text-3xl font-bold tracking-tight" style={{ color: k.color, fontFamily: "JetBrains Mono,monospace" }}>{k.value}</p>
                  <p className="text-[12px] text-muted-foreground mt-1 font-medium">{k.label}</p>
                </div>
              </motion.div>
            );
          })}
        </div>

        {/* Topology + Alerts row */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
          <div className="xl:col-span-2">
            <NetworkTopologyGraph isDark={isDark} assets={showDemo ? DEMO_ASSETS : (enrichedAssets && enrichedAssets.length > 0 ? enrichedAssets : discoveredDevices)}/>
          </div>

          {/* Recent Alerts */}
          <div className="flex flex-col rounded-2xl border border-border bg-card overflow-hidden shadow-sm">
            <div className="px-5 py-3.5 border-b border-border flex items-center justify-between">
              <p className="text-sm font-semibold text-foreground">Recent Alerts</p>
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-red-500/10 text-red-400 border border-red-500/25">{displayAlerts.length} active</span>
            </div>
            <div className="flex-1 divide-y divide-border overflow-y-auto max-h-[400px]">
              {displayAlerts.map((a, i) => (
                <motion.div key={i} initial={{ opacity: 0, x: 8 }} animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.08 + i * 0.06 }}
                  className="px-4 py-3 hover:bg-secondary/50 transition-colors">
                  <div className="flex items-start gap-2.5">
                    <span className="w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0"
                      style={{ background: riskColor[a.sev] || "#3B82F6" }}/>
                    <div className="flex-1 min-w-0">
                      <p className="text-[12px] text-foreground/85 leading-snug">{a.msg}</p>
                      <p className="text-[10px] text-muted-foreground mt-1">{a.time}</p>
                    </div>
                    <span className="text-[10px] px-1.5 py-0.5 rounded border flex-shrink-0 font-semibold"
                      style={{ color: riskColor[a.sev] || "#3B82F6", borderColor: `${riskColor[a.sev] || "#3B82F6"}35`, background: `${riskColor[a.sev] || "#3B82F6"}10` }}>
                      {a.sev.toUpperCase().slice(0,4)}
                    </span>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </div>

        {/* Protocol Risk row */}
        <div className="bg-card border border-border rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <p className="text-sm font-semibold text-foreground">Protocol Risk Exposure</p>
            <span className="text-[11px] text-muted-foreground">{getProtoCount()} protocols detected</span>
          </div>
          <div className="space-y-3">
            {displayProtocolRisk.map((p, i) => (
              <motion.div key={p.name} initial={{ opacity: 0, scaleX: 0 }} animate={{ opacity: 1, scaleX: 1 }}
                transition={{ delay: 0.15 + i * 0.07, ease: "easeOut" }}
                className="flex items-center gap-4">
                <span className="w-24 text-[12px] font-mono font-semibold text-foreground flex-shrink-0"
                  style={{ fontFamily: "JetBrains Mono,monospace" }}>{p.name}</span>
                <div className="flex-1 h-2 rounded-full bg-secondary overflow-hidden">
                  <motion.div className="h-full rounded-full"
                    initial={{ width: 0 }} animate={{ width: `${p.pct}%` }}
                    transition={{ delay: 0.2 + i * 0.07, duration: 0.7, ease: "easeOut" }}
                    style={{ background: riskColor[p.risk] || "#3B82F6" }}/>
                </div>
                <span className="w-8 text-right text-[11px] font-mono text-muted-foreground flex-shrink-0"
                  style={{ fontFamily: "JetBrains Mono,monospace" }}>{p.pct}%</span>
                <span className="text-[10px] px-2 py-0.5 rounded border font-semibold w-16 text-center flex-shrink-0"
                  style={{ color: riskColor[p.risk] || "#3B82F6", borderColor: `${riskColor[p.risk] || "#3B82F6"}35`, background: `${riskColor[p.risk] || "#3B82F6"}10` }}>
                  {p.risk.toUpperCase().slice(0,4)}
                </span>
              </motion.div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
}

const MODELS = [
  { value: "auto",               label: "Vajra Analyst Auto", desc: "Adaptive routing: fast parsing, deep reporting" },
  { value: "vajra-analyst",      label: "Vajra Analyst Pro",  desc: "Deep reasoning 4B model for complex assessments" },
  { value: "vajra-analyst-lite", label: "Vajra Analyst Lite", desc: "Fast CPU-optimized 1.5B model for standard queries" },
  { value: "offline",            label: "Vajra Offline",      desc: "Instant regex-based parsing (no LLM latency)" }
];

const MODEL_LABELS: Record<string, string> = {
  "vajra-analyst-lite": "Vajra Analyst Lite",
  "vajra-analyst":      "Vajra Analyst Pro",
  "auto":               "Vajra Analyst Auto",
  "offline":            "Vajra Offline"
};

// ─── Chat Area ────────────────────────────────────────────────────────────────

function ChatArea({ 
  messages, 
  isTyping, 
  onSend, 
  onAuthResponse,
  discoveredDevices = [],
  enrichedAssets = [],
  vulnerabilities = [],
  recommendations = [],
  selectedModel,
  setSelectedModel,
  onStop,
  onRegenerate
}: { 
  messages: Message[]; 
  isTyping: boolean; 
  onSend: (q: string) => void; 
  onAuthResponse?: (resp: string) => void;
  discoveredDevices?: any[];
  enrichedAssets?: any[];
  vulnerabilities?: any[];
  recommendations?: any[];
  selectedModel: string;
  setSelectedModel: (val: string) => void;
  onStop: () => void;
  onRegenerate?: () => void;
}) {
  const [input, setInput] = useState("");
  const [modelMenuOpen, setModelMenuOpen] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const taRef     = useRef<HTMLTextAreaElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, isTyping]);

  function send() {
    const q = input.trim(); if (!q) return;
    setInput("");
    if (taRef.current) taRef.current.style.height = "24px";
    onSend(q);
  }

  // Show all remaining pipeline steps when not currently streaming
  const isBackendStreaming = isTyping;
  const pipelineActions = [];
  if (!isBackendStreaming) {
    const hasStep1 = messages.some(m => m.responseType === "discovery" || (m.devices && m.devices.length > 0));
    const hasStep2 = messages.some(m => m.responseType === "assets" || (m.assets && m.assets.length > 0));
    const hasStep3 = messages.some(m => m.responseType === "vulnerabilities" || (m.findings && m.findings.length > 0));
    const hasStep4 = messages.some(m => m.responseType === "recommendations" || (m.recommendations && m.recommendations.length > 0));

    if (!hasStep1) {
      pipelineActions.push({ 
        label: "🔍 Step 1: Discover Assets", 
        prompt: "Discover all ICS/SCADA assets on the network",
        color: "blue"
      });
    }
    if (hasStep1 && !hasStep2) {
      pipelineActions.push({ 
        label: "⚙️ Step 2: Identify Vendors & Roles", 
        prompt: "Enrich active assets and identify their functional process roles",
        color: "purple"
      });
    }
    if (hasStep2 && !hasStep3) {
      pipelineActions.push({ 
        label: "🛡️ Step 3: Assess Vulnerabilities", 
        prompt: "Perform a vulnerability assessment against the enriched assets",
        color: "orange"
      });
    }
    if (hasStep3 && !hasStep4) {
      pipelineActions.push({ 
        label: "📋 Step 4: Generate Remediation Plan", 
        prompt: "Generate prioritized remediation and mitigation recommendations for these findings",
        color: "green"
      });
    }
  }

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {!messages.some(m => m.role === "user") ? (
        <WelcomeState onSend={(q, t) => onSend(q)}/>
      ) : (
        <div className="flex-1 overflow-y-auto">
          <div className="max-w-3xl mx-auto px-4 py-8 space-y-8">
            {messages.map(m => <MessageBubble key={m.id} msg={m} onAuthResponse={onAuthResponse} onRegenerate={onRegenerate}/>)}
            <AnimatePresence>{isTyping && <TypingBubble/>}</AnimatePresence>
            <div ref={bottomRef}/>
          </div>
        </div>
      )}

      {/* Input bar */}
      <div className="flex-shrink-0 px-4 pb-4 pt-3 bg-background border-t border-border">
        <div className="max-w-3xl mx-auto">
          
          {/* Pipeline Step Suggestion Bubbles — shown only when backend is idle */}
          {pipelineActions.length > 0 && !isTyping && (
            <div className="flex flex-wrap justify-center gap-2 mb-3">
              {pipelineActions.map((action, i) => {
                const colorMap: Record<string, string> = {
                  blue:   "border-blue-500/30   bg-blue-500/10   hover:bg-blue-500/20   text-blue-400",
                  purple: "border-purple-500/30 bg-purple-500/10 hover:bg-purple-500/20 text-purple-400",
                  orange: "border-orange-500/30 bg-orange-500/10 hover:bg-orange-500/20 text-orange-400",
                  green:  "border-green-500/30  bg-green-500/10  hover:bg-green-500/20  text-green-400",
                };
                return (
                  <motion.button
                    key={i}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.06 }}
                    onClick={() => onSend(action.prompt)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-full border text-[12px] font-bold transition-all shadow-sm cursor-pointer ${colorMap[action.color] || colorMap.blue}`}
                  >
                    {action.label} <ArrowRight className="w-3.5 h-3.5"/>
                  </motion.button>
                );
              })}
            </div>
          )}

          <div className="flex items-end gap-3 bg-card border border-border rounded-xl px-4 py-3 focus-within:border-primary/40 transition-colors shadow-sm">
            <div className="w-6 h-6 rounded-md overflow-hidden flex-shrink-0 mb-0.5"
              style={{ border: "1px solid rgba(212,160,23,0.3)" }}>
              <img src={vajraLogo} alt="Vajra OT" className="w-full h-full object-cover"/>
            </div>
            <textarea ref={taRef} value={input}
              onChange={e => { setInput(e.target.value); e.target.style.height = "24px"; e.target.style.height = Math.min(e.target.scrollHeight, 120) + "px"; }}
              onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
              placeholder="Describe assessment objective (e.g., 'scan OT network', 'assess vulnerabilities')"
              className="flex-1 bg-transparent text-sm resize-none outline-none placeholder:text-muted-foreground leading-6"
              style={{ height: "24px", minHeight: "24px" }}/>
            
            {/* Model selector dropup */}
            <div className="relative flex-shrink-0 mb-0.5">
              <button
                type="button"
                onClick={() => setModelMenuOpen(o => !o)}
                className="flex items-center gap-1 text-[10px] font-bold px-2.5 py-1.5 rounded-lg border border-border bg-secondary text-foreground hover:bg-secondary/80 transition-all cursor-pointer select-none"
              >
                <Cpu className="w-3.5 h-3.5 text-blue-400"/>
                <span>{MODEL_LABELS[selectedModel] || selectedModel}</span>
                <ChevronDown className={`w-3.5 h-3.5 transition-transform duration-200 ${modelMenuOpen ? "rotate-180" : ""}`}/>
              </button>

              <AnimatePresence>
                {modelMenuOpen && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setModelMenuOpen(false)} />
                    <motion.div
                      initial={{ opacity: 0, y: 10, scale: 0.95 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 10, scale: 0.95 }}
                      transition={{ duration: 0.15, ease: "easeOut" }}
                      className="absolute bottom-full right-0 mb-2 w-64 bg-card border border-border rounded-xl shadow-xl z-50 p-1.5 space-y-1"
                    >
                      {MODELS.map((model) => (
                        <button
                          key={model.value}
                          type="button"
                          onClick={() => {
                            setSelectedModel(model.value);
                            setModelMenuOpen(false);
                          }}
                          className={`w-full flex flex-col items-start gap-0.5 px-3 py-2 rounded-lg text-left transition-colors cursor-pointer ${
                            selectedModel === model.value
                              ? "bg-blue-600 text-white"
                              : "hover:bg-secondary text-foreground"
                          }`}
                        >
                          <span className="text-[11px] font-bold">{model.label}</span>
                          <span className={`text-[9px] ${selectedModel === model.value ? "text-blue-100" : "text-muted-foreground"}`}>
                            {model.desc}
                          </span>
                        </button>
                      ))}
                    </motion.div>
                  </>
                )}
              </AnimatePresence>
            </div>

            {isTyping ? (
              <motion.button 
                type="button"
                onClick={onStop} 
                whileTap={{ scale: 0.9 }}
                className="w-8 h-8 rounded-lg flex items-center justify-center bg-red-500/20 border border-red-500/30 text-red-400 hover:bg-red-500/30 transition-opacity flex-shrink-0 cursor-pointer"
                title="Stop generation"
              >
                <Square className="w-3 h-3 fill-red-400 text-red-400"/>
              </motion.button>
            ) : (
              <motion.button onClick={send} disabled={!input.trim()} whileTap={{ scale: 0.9 }}
                className="w-8 h-8 rounded-lg flex items-center justify-center hover:opacity-90 disabled:opacity-30 disabled:cursor-not-allowed transition-opacity flex-shrink-0"
                style={{ background: "rgba(59,130,246,0.2)", border: "1px solid rgba(59,130,246,0.3)" }}>
                <Send className="w-3.5 h-3.5 text-blue-400"/>
              </motion.button>
            )}
          </div>
          <p className="text-center text-[11px] text-muted-foreground/50 mt-2">
            Press Enter to send, Shift+Enter for newline
          </p>
        </div>
      </div>
    </div>
  );
}

// Helper to fetch dummy messages for static conversations
function getDummyMessages(id: string): Message[] {
  const time = new Date();
  switch (id) {
    case "c1":
      return [
        { id: "c1-m1", role: "user", content: "Discover all active assets on the network", timestamp: new Date(time.getTime() - 600000) },
        { id: "c1-m2", role: "assistant", content: "🔍 **Active Discovery Phase** completed.\n\nDevices mapped:\n1. **Siemens S7-1500** at `192.168.10.12`\n2. **Rockwell ControlLogix** at `192.168.10.24`\n3. **SEL-751** feeder relay at `192.168.10.45`\n\nZones identified: `OT-ZONE-A` (Control), `OT-ZONE-B` (Supervision). Network segmentation audit flags a single flat broadcast domain.", timestamp: new Date(time.getTime() - 580000) }
      ];
    case "c2":
      return [
        { id: "c2-m1", role: "user", content: "Review vulnerabilities and firmware configuration gaps", timestamp: new Date(time.getTime() - 400000) },
        { id: "c2-m2", role: "assistant", content: "🛡️ **Vulnerability Assessment findings**:\n\n• **Siemens S7-1500** (Firmware v2.9.2) - Outdated firmware signature, susceptible to known CVE-2023-44193 RCE.\n• **SEL-751** - Insecure SNMP community polling enabled using default strings.\n• **OpenPLC** - Susceptible to memory exhaustion and buffer overflows.", timestamp: new Date(time.getTime() - 380000) }
      ];
    default:
      return [
        { id: "c-m1", role: "user", content: "Identify active SCADA protocols in use", timestamp: new Date(time.getTime() - 200000) },
        { id: "c-m2", role: "assistant", content: "⚙️ **Protocol Signature Analysis**:\n\nActive fieldbus protocols found:\n- **Modbus/TCP** (Port 502) - Unauthenticated control commands.\n- **S7Comm** (Port 102) - Plaintext engineering data.\n- **OPC-UA** (Port 4840) - Secured telemetry loops.", timestamp: new Date(time.getTime() - 180000) }
      ];
  }
}

// Helper to fetch session storage items safely
function getSessionItem<T>(key: string, fallback: T): T {
  try {
    const s = sessionStorage.getItem(key);
    return s ? JSON.parse(s) : fallback;
  } catch {
    return fallback;
  }
}

function setSessionItem(key: string, val: any) {
  try {
    sessionStorage.setItem(key, JSON.stringify(val));
  } catch {}
}

// Helper to write messages to storage safely
function saveMessagesToStorage(convId: string | null, msgs: Message[]) {
  try {
    const key = convId ? `vajra-chat-history-${convId}` : "vajra-chat-history-current";
    localStorage.setItem(key, JSON.stringify(msgs));
  } catch {}
}

// ─── App Root ─────────────────────────────────────────────────────────────────

export default function App() {
  const [loading,       setLoading]       = useState(true);
  const [isDark,        setIsDark]        = useState(() => {
    try { return localStorage.getItem("vajra-dark-mode") === "true"; } catch { return false; }
  });
  const [sidebarOpen,   setSidebarOpen]   = useState(true);
  const [mobileSidebar, setMobileSidebar] = useState(false);
  const [currentPage,   setCurrentPage]   = useState<Page>(() => getSessionItem<Page>("vajra-current-page", "dashboard"));
  const [messages,      setMessages]      = useState<Message[]>(() => {
    try {
      const saved = localStorage.getItem("vajra-chat-history-current");
      if (saved) {
        const parsed = JSON.parse(saved);
        return parsed.map((m: any) => ({ ...m, timestamp: new Date(m.timestamp) }));
      }
    } catch {}
    return [];
  });
  const [isTyping,      setIsTyping]      = useState(false);
  const [apiOnline,     setApiOnline]     = useState(false);
  
  const [isMuted, setIsMuted] = useState(() => {
    try {
      const saved = localStorage.getItem("vajra-notifications-muted");
      return saved === "true";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem("vajra-notifications-muted", isMuted.toString());
    } catch {}
  }, [isMuted]);
  const [rightPanel,    setRightPanel]    = useState<RightPanelItem | null>(null);
  const [activeConvId,  setActiveConvId]  = useState<string | null>(() => getSessionItem<string | null>("vajra-active-conv-id", null));

  const messagesRef = useRef(messages);
  messagesRef.current = messages;

  // Live states from the backend (persisted in sessionStorage to prevent HMR loss; clears on tab close)
  const [discoveredDevices, setDiscoveredDevices] = useState<any[]>(() => getSessionItem("vajra-discovered", []));
  const [enrichedAssets,    setEnrichedAssets]    = useState<any[]>(() => getSessionItem("vajra-enriched", []));
  const [vulnerabilities,   setVulnerabilities]   = useState<any[]>(() => getSessionItem("vajra-vulns", []));
  const [recommendations,   setRecommendations]   = useState<any[]>(() => getSessionItem("vajra-recs", []));

  // Toggle viewMode ("live" or "default") - shared state to sync graph, topology page, and CVE lists
  const [viewMode, setViewMode] = useState<"live" | "default">(() => getSessionItem<"live" | "default">("vajra-view-mode", "live"));
  const [showSimControls, setShowSimControls] = useState(false);
  const showDemo = viewMode === "default";

  // Fallback and realtime threat alert states
  const [isMockFallback,    setIsMockFallback]    = useState(() => getSessionItem<boolean>("vajra-mock-fallback", false));
  const [activeToast,       setActiveToast]       = useState<any | null>(null);

  const [selectedModel, setSelectedModel] = useState<string>(() => {
    try {
      const saved = localStorage.getItem("vajra-selected-model");
      return saved || "auto";
    } catch {
      return "auto";
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem("vajra-selected-model", selectedModel);
    } catch {}
  }, [selectedModel]);

  const useLLM = selectedModel !== "offline";

  // Synchronise state changes to sessionStorage
  useEffect(() => { setSessionItem("vajra-current-page", currentPage); }, [currentPage]);
  useEffect(() => { setSessionItem("vajra-active-conv-id", activeConvId); }, [activeConvId]);
  useEffect(() => { setSessionItem("vajra-discovered", discoveredDevices); }, [discoveredDevices]);
  useEffect(() => { setSessionItem("vajra-enriched", enrichedAssets); }, [enrichedAssets]);
  useEffect(() => { setSessionItem("vajra-vulns", vulnerabilities); }, [vulnerabilities]);
  useEffect(() => { setSessionItem("vajra-recs", recommendations); }, [recommendations]);
  useEffect(() => { setSessionItem("vajra-view-mode", viewMode); }, [viewMode]);
  useEffect(() => { setSessionItem("vajra-mock-fallback", isMockFallback); }, [isMockFallback]);

  // Method to toggle online/offline status of a device in the active session list
  const toggleDeviceStatus = useCallback((hostnameOrName: string) => {
    const keyword = hostnameOrName.toLowerCase();
    let prevStatus: "active" | "inactive" | null = null;
    let targetName = hostnameOrName;

    const toggle = (list: any[]) => list.map(d => {
      const match = (d.hostname || d.name || "").toLowerCase();
      const isConveyor = match.includes("conveyor") && keyword.includes("conveyor");
      const isPackaging = match.includes("packaging") && keyword.includes("packaging");
      const isAssembly = match.includes("assembly") && keyword.includes("assembly");
      const isSafety = match.includes("safety") && keyword.includes("safety");
      const isHoneypot = (match.includes("honeypot") || match.includes("conpot")) && (keyword.includes("honeypot") || keyword.includes("conpot"));
      const isMatch = match === keyword;

      if (isConveyor || isPackaging || isAssembly || isSafety || isHoneypot || isMatch) {
        prevStatus = (d.status === "inactive" || d.status === "offline") ? "inactive" : "active";
        targetName = d.hostname || d.name || hostnameOrName;
        return { ...d, status: (d.status === "inactive" || d.status === "offline") ? "active" : "inactive" };
      }
      return d;
    });

    setDiscoveredDevices(prev => toggle(prev));
    setEnrichedAssets(prev => toggle(prev));

    if (prevStatus !== null) {
      const isOfflineNow = prevStatus === "active";
      const newAlert = {
        sev: isOfflineNow ? "critical" : "info",
        msg: isOfflineNow 
          ? `⚠️ Device Offline: ${targetName} has become INACTIVE!` 
          : `✓ Device Online: ${targetName} is now ACTIVE!`,
        desc: isOfflineNow 
          ? `${targetName} power loop was disconnected via Simulation Lab controls.` 
          : `${targetName} connection re-established. Port responders returned valid SCADA telemetry.`,
        time: "Just now",
        target: targetName
      };
      setActiveToast(newAlert);
      setTimeout(() => setActiveToast(null), 6000);
    }
  }, []);

  // Persist messages to localStorage whenever they change under the active key
  useEffect(() => {
    saveMessagesToStorage(activeConvId, messages);
  }, [messages]);

  useEffect(() => {
    try { localStorage.setItem("vajra-dark-mode", String(isDark)); } catch { /* quota exceeded */ }
  }, [isDark]);

  // Saved conversations — persist list of sessions across refreshes
  const [savedConvs, setSavedConvs] = useState<ConvItem[]>(() => {
    try { const s = localStorage.getItem("vajra-saved-convs"); return s ? JSON.parse(s) : []; } catch { return []; }
  });
  useEffect(() => {
    try { localStorage.setItem("vajra-saved-convs", JSON.stringify(savedConvs)); } catch {}
  }, [savedConvs]);

  // WebSocket reference
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<any>(null);

  const triggerSimulatedThreat = useCallback(() => {
    const hasDevices = discoveredDevices.length > 0;
    // Scale actionType so that if no devices are scanned yet, we do not hit PATH C (inactive devices)
    const actionType = hasDevices ? Math.random() : (Math.random() * 0.7);

    if (actionType < 0.4) {
      // PATH A: Standard Vulnerability Alert
      const threatPool = [
        {
          sev: "critical",
          msg: "🚨 Unauthorized Modbus Write code 6 issued against PLC-01 (Conveyor)!",
          desc: "An unexpected Modbus command attempted to modify holding register 40012 (Conveyor Speed Control) from unauthorized IP 192.168.1.145.",
          time: "Just now",
          target: "PLC-01 Conveyor"
        },
        {
          sev: "critical",
          msg: "⚠️ OpenPLC buffer overflow payload signature detected on PLC-04!",
          desc: "Intrusion Detection System (IDS) captured a malformed TCP packet on port 5020 containing a stack exhaustion payload matching CVE-2021-31664.",
          time: "Just now",
          target: "PLC-04 Safety Controller"
        },
        {
          sev: "high",
          msg: "🔒 External IP port sweep detected on Schneider PLC-02!",
          desc: "Multiple rapid connection requests observed on Modbus port 502 originating from public subnet WAN. Possible pre-exploitation scanning.",
          time: "Just now",
          target: "PLC-02 Packaging"
        },
        {
          sev: "medium",
          msg: "📡 Unsolicited SNMP community string polling on WAGO PLC-03!",
          desc: "A polling scan using the default community string 'public' was executed against WAGO controller port 161.",
          time: "Just now",
          target: "PLC-03 Robotic Assembly"
        }
      ];

      const randomThreat = threatPool[Math.floor(Math.random() * threatPool.length)];
      const newAlert = {
        ...randomThreat,
        id: "alert-" + Date.now(),
        timestamp: new Date()
      };

      // Show toast notification
      setActiveToast(newAlert);
      setTimeout(() => setActiveToast(null), 6000);

      // Append to live vulnerabilities list
      setVulnerabilities(prev => {
        const newFinding = {
          id: "finding-realtime-" + Date.now(),
          asset_id: randomThreat.target.includes("PLC-01") ? "asset-001" : randomThreat.target.includes("PLC-02") ? "asset-002" : randomThreat.target.includes("PLC-03") ? "asset-003" : "asset-004",
          finding_type: "realtime_alert",
          severity: randomThreat.sev === "critical" ? "Critical" : randomThreat.sev === "high" ? "High" : "Medium",
          title: randomThreat.msg,
          description: randomThreat.desc,
          evidence: "Realtime IDS Packet Capture trigger.",
          cve: randomThreat.msg.includes("CVE-2021-31664") ? "CVE-2021-31664" : "LIVE-ALERT",
          cvss_score: randomThreat.sev === "critical" ? 9.8 : 7.5,
          last_seen: new Date().toISOString()
        };
        return [newFinding, ...prev];
      });
    } 
    else if (actionType < 0.7) {
      // PATH B: Rogue Device Added
      const rogueIp = "192.168.1.99";
      const newRogueDevice = {
        id: "asset-rogue-" + Date.now(),
        hostname: "unauthorized-laptop-99",
        ip: rogueIp,
        vendor: "Apple Inc.",
        model: "MacBook Air",
        firmware_version: "macOS 14.5",
        protocols: ["HTTP", "TCP-SSH"],
        status: "active",
        criticality: "Critical",
        ports: [22, 80],
        last_seen: new Date().toISOString()
      };

      // Add to discovered and enriched list if not already there
      setDiscoveredDevices(prev => {
        if (prev.some(d => d.ip === rogueIp)) return prev;
        return [...prev, newRogueDevice];
      });
      setEnrichedAssets(prev => {
        if (prev.some(d => d.ip === rogueIp)) return prev;
        return [...prev, newRogueDevice];
      });

      const newAlert = {
        sev: "critical",
        msg: "🚨 Rogue Asset Added: Unauthorized terminal connected to OT-ZONE-A!",
        desc: `New active host detected on local subnet: ${newRogueDevice.hostname} (${rogueIp}). The device is scanning Modbus TCP endpoints.`,
        time: "Just now",
        target: "Network Segment A"
      };

      setActiveToast(newAlert);
      setTimeout(() => setActiveToast(null), 6000);
    } 
    else {
      // PATH C: Device Inactive (PLC-04 or PLC-01 goes offline due to crash)
      const targets = [
        { id: "asset-004", name: "PLC-04 Safety Controller", desc: "Safety control loops interrupted. Device is unresponsive on ports 502/5020." },
        { id: "asset-001", name: "PLC-01 Conveyor", desc: "Conveyor transport loop halted. Communication timeout detected." }
      ];
      const target = targets[Math.floor(Math.random() * targets.length)];

      let modified = false;

      setDiscoveredDevices(prev => {
        return prev.map(d => {
          if (d.id === target.id) {
            modified = true;
            return { ...d, status: "inactive" };
          }
          return d;
        });
      });

      setEnrichedAssets(prev => {
        return prev.map(a => {
          if (a.id === target.id) {
            modified = true;
            return { ...a, status: "inactive" };
          }
          return a;
        });
      });

      if (modified) {
        const newAlert = {
          sev: "critical",
          msg: `⚠️ Device Offline: ${target.name} has become INACTIVE!`,
          desc: `${target.name} crashed or was disconnected from network. ${target.desc}`,
          time: "Just now",
          target: target.name
        };

        setActiveToast(newAlert);
        setTimeout(() => setActiveToast(null), 6000);
      }
    }
  }, [discoveredDevices]);

  useEffect(() => {
    // Trigger a simulated threat every 8 seconds to demonstrate real-time alert changes dynamically
    // Only run if the user has completed the discovery scan (discoveredDevices is populated)
    if (discoveredDevices.length === 0) return;

    const timer = setInterval(() => {
      triggerSimulatedThreat();
    }, 8000);
    return () => clearInterval(timer);
  }, [discoveredDevices.length, triggerSimulatedThreat]);

  const handleRegenerate = () => {
    if (isTyping) return;
    const lastUserMsg = [...messages].reverse().find(m => m.role === "user");
    if (!lastUserMsg) return;

    const socket = wsRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) return;

    setIsTyping(true);

    const lastAssistantMsg = [...messages].reverse().find(m => m.role === "assistant");
    if (lastAssistantMsg) {
      activeMsgId.current = lastAssistantMsg.id;
      setMessages(prev => prev.map(m => m.id === lastAssistantMsg.id ? { 
        ...m, 
        content: "", 
        isNew: true, 
        statusLogs: [], 
        responseType: undefined,
        devices: undefined,
        assets: undefined,
        findings: undefined,
        recommendations: undefined
      } : m));
    } else {
      const aiId = "assistant-" + Date.now();
      activeMsgId.current = aiId;
      setMessages(prev => [...prev, { id: aiId, role: "assistant", content: "", timestamp: new Date(), isNew: true }]);
    }

    try {
      socket.send(JSON.stringify({ message: lastUserMsg.content, use_llm: useLLM, model: selectedModel }));
    } catch (err) {
      console.error(err);
      setIsTyping(false);
    }
  };

  const applyEventToMessage = useCallback((msg: any, event: any) => {
    if (event.mode) msg.mode = event.mode;
    if (event.data_source) msg.data_source = event.data_source;
    switch (event.type) {
      case "status":
        if (!msg.statusLogs) msg.statusLogs = [];
        msg.statusLogs = [...msg.statusLogs, { agent: event.agent, message: event.message, time: new Date().toLocaleTimeString() }];
        if (event.message && (event.message.includes("No physical testbed") || event.message.includes("No real testbed") || event.message.includes("fallback") || event.message.includes("simulated"))) {
          setIsMockFallback(true);
        }
        break;
      case "chunk":
        msg.content += event.text;
        break;
      case "auth_request":
        msg.content = event.message || msg.content;
        msg.authRequest = true;
        break;
      case "device_cards":
        msg.responseType = "discovery";
        msg.devices = event.devices;
        setDiscoveredDevices(event.devices);
        break;
      case "device_functionality_cards":
        msg.responseType = "assets";
        msg.assets = event.devices;
        setEnrichedAssets(event.devices);
        break;
      case "vulnerability_cards":
        msg.responseType = "vulnerabilities";
        msg.findings = event.findings;
        setVulnerabilities(event.findings);
        break;
      case "recommendation_cards":
        msg.responseType = "recommendations";
        msg.recommendations = event.recommendations;
        setRecommendations(event.recommendations);
        break;
      default:
        console.warn("Unknown event type:", event.type);
    }
  }, []);

  const handleIncomingEvent = useCallback((eventData: any) => {
    setMessages(prev => {
      const lastMsg = prev[prev.length - 1];
      if (!lastMsg || lastMsg.role === "user") {
        setIsTyping(false);
        const newAssistantMsg = {
          id: "assistant-" + Date.now(),
          role: "assistant",
          content: "",
          timestamp: new Date(),
          isNew: true,
          statusLogs: [],
          responseType: undefined,
          devices: undefined,
          assets: undefined,
          findings: undefined,
          recommendations: undefined,
          authRequest: false
        };
        applyEventToMessage(newAssistantMsg, eventData);
        return [...prev, newAssistantMsg];
      }
      if (lastMsg.role === "assistant") {
        const updatedMsg = { ...lastMsg, isNew: false };
        applyEventToMessage(updatedMsg, eventData);
        return [...prev.slice(0, -1), updatedMsg];
      }
      return prev;
    });
  }, [applyEventToMessage]);

  const syncSessionWithBackend = useCallback((chatMessages: Message[]) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: "sync_session",
        history: chatMessages.map(m => ({
          role: m.role,
          content: m.content,
          devices: m.devices,
          assets: m.assets,
          findings: m.findings,
          recommendations: m.recommendations
        }))
      }));
    }
  }, []);

  const connectWS = useCallback(() => {
    if (wsRef.current && (wsRef.current.readyState === WebSocket.CONNECTING || wsRef.current.readyState === WebSocket.OPEN)) {
      return;
    }
    console.log("Connecting to WebSocket backend...");
    const socket = new WebSocket("ws://127.0.0.1:8000/api/v1/chat");
    wsRef.current = socket;

    socket.onopen = () => {
      console.log("WebSocket connection established");
      setApiOnline(true);
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      // Send chat history so backend Planner session is populated
      syncSessionWithBackend(messagesRef.current);
    };

    socket.onclose = () => {
      console.log("WebSocket connection closed");
      setApiOnline(false);
      if (!reconnectTimeoutRef.current) {
        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectTimeoutRef.current = null;
          connectWS();
        }, 4000);
      }
    };

    socket.onerror = () => {
      setApiOnline(false);
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleIncomingEvent(data);
      } catch (err) {
        console.error("Failed to parse socket message", err);
      }
    };
  }, [handleIncomingEvent, syncSessionWithBackend]);

  useEffect(() => {
    connectWS();
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
    };
  }, [connectWS]);

  const stopGeneration = useCallback(() => {
    setIsTyping(false);
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    setTimeout(() => {
      connectWS();
    }, 100);
  }, [connectWS]);

  const send = useCallback((query: string) => {
    setMessages(p => [...p, { id: Date.now().toString(), role: "user", content: query, timestamp: new Date() }]);
    setCurrentPage("chat");
    setIsTyping(true);

    const socket = wsRef.current;
    console.log("WebSocket send triggered. ReadyState:", socket ? socket.readyState : "null");

    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ message: query, use_llm: useLLM, model: selectedModel }));
    } else if (socket && socket.readyState === WebSocket.CONNECTING) {
      console.log("WebSocket is connecting... Waiting to send message.");
      // Wait for it to open and then send
      const checkInterval = setInterval(() => {
        if (socket.readyState === WebSocket.OPEN) {
          clearInterval(checkInterval);
          socket.send(JSON.stringify({ message: query, use_llm: useLLM, model: selectedModel }));
        } else if (socket.readyState !== WebSocket.CONNECTING) {
          clearInterval(checkInterval);
          setMessages(p => [...p, {
            id: Date.now().toString(),
            role: "assistant",
            content: "⚠️ **The backend service connection failed.**\n\nPlease launch the FastAPI server using `python backend/main.py` and then click the *API Offline (Retry)* button to reconnect.",
            timestamp: new Date()
          }]);
          setIsTyping(false);
        }
      }, 200);
    } else {
      setTimeout(() => {
        setMessages(p => [...p, {
          id: Date.now().toString(),
          role: "assistant",
          content: "⚠️ **The backend service is currently offline.**\n\nPlease launch the FastAPI server using `python backend/main.py` and then click the *API Offline (Retry)* button in the top header to reconnect.",
          timestamp: new Date()
        }]);
        setIsTyping(false);
      }, 900);
    }
  }, [useLLM, selectedModel]);

  const handleAuthResponse = useCallback((response: string) => {
    setMessages(p => [...p, {
      id: "user-auth-" + Date.now(),
      role: "user",
      content: response === "y" ? "Approve Scan" : "Deny Scan",
      timestamp: new Date()
    }]);

    setMessages(p => {
      const copy = [...p];
      for (let i = copy.length - 1; i >= 0; i--) {
        if (copy[i].role === "assistant" && (copy[i] as any).authRequest) {
          copy[i] = { ...copy[i], authRequest: false };
          break;
        }
      }
      return copy;
    });

    setIsTyping(true);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ message: response }));
    }
  }, []);

  const selectConv = useCallback((id: string) => {
    // 1. Save current chat history before leaving
    saveMessagesToStorage(activeConvId, messages);

    // 2. Switch conversation ID
    setActiveConvId(id);
    setMobileSidebar(false);
    setCurrentPage("chat");

    // 3. Load chat history for the newly selected conversation from localStorage
    let loadedMessages: Message[] = [];
    try {
      const saved = localStorage.getItem(`vajra-chat-history-${id}`);
      loadedMessages = saved ? JSON.parse(saved).map((m: any) => ({ ...m, timestamp: new Date(m.timestamp) })) : [];
    } catch {
      loadedMessages = [];
    }
    setMessages(loadedMessages);

    // 4. Restore active dashboard states from message payloads
    let restoredDevices: any[] = [];
    let restoredAssets: any[] = [];
    let restoredVulns: any[] = [];
    let restoredRecs: any[] = [];

    loadedMessages.forEach(m => {
      if (m.devices && m.devices.length > 0) restoredDevices = m.devices;
      if (m.assets && m.assets.length > 0) restoredAssets = m.assets;
      if (m.findings && m.findings.length > 0) restoredVulns = m.findings;
      if (m.recommendations && m.recommendations.length > 0) restoredRecs = m.recommendations;
    });

    setDiscoveredDevices(restoredDevices);
    setEnrichedAssets(restoredAssets);
    setVulnerabilities(restoredVulns);
    setRecommendations(restoredRecs);

    // 5. Synchronize history with backend so the local model is aware of the previous turns
    syncSessionWithBackend(loadedMessages);
  }, [activeConvId, messages, syncSessionWithBackend]);

  // Delete a conversation from the sidebar and wipe its stored messages
  const deleteConv = useCallback((id: string) => {
    setSavedConvs(prev => prev.filter(c => c.id !== id));
    try { localStorage.removeItem(`vajra-chat-history-${id}`); } catch {}
    // If it was the active conversation, start a fresh chat
    if (activeConvId === id) {
      setActiveConvId(null);
      setMessages([]);
      setDiscoveredDevices([]);
      setEnrichedAssets([]);
      setVulnerabilities([]);
      setRecommendations([]);
      setCurrentPage("chat");
    }
  }, [activeConvId]);

  // Rename a conversation in the sidebar list
  const renameConv = useCallback((id: string, newTitle: string) => {
    setSavedConvs(prev => prev.map(c => c.id === id ? { ...c, title: newTitle } : c));
  }, []);

  function newChat() {
    // Save current session to sidebar history before clearing
    if (messages.length > 0) {
      const firstUserMsg = messages.find(m => m.role === "user");
      const title = firstUserMsg 
        ? firstUserMsg.content.slice(0, 50) + (firstUserMsg.content.length > 50 ? "…" : "")
        : "Untitled Session";
      const convId = activeConvId || ("live-" + Date.now());
      const convEntry: ConvItem = {
        id: convId,
        title,
        time: new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }),
      };
      
      saveMessagesToStorage(convId, messages);

      if (!activeConvId) {
        setSavedConvs(prev => [convEntry, ...prev.slice(0, 19)]); // keep max 20
      }
    }

    setActiveConvId(null);
    setCurrentPage("chat");
    setMobileSidebar(false);
    setRightPanel(null);
    
    // Clear localStorage current history so new chat starts fresh
    try {
      localStorage.removeItem("vajra-chat-history-current");
    } catch { /* ignore */ }
    
    setMessages([]);
    syncSessionWithBackend([]);

    // Reconnect to backend to start a fresh Planner session
    if (wsRef.current) {
      wsRef.current.close();
    }
    connectWS();
  }

  const sbProps = {
    isDark,
    onToggleTheme: () => setIsDark(d => !d),
    currentPage,
    onNavigate: (p: Page) => setCurrentPage(p),
    activeConvId,
    onSelectConv: selectConv,
    onNewChat: newChat,
    savedConvs,
    onDeleteConv: deleteConv,
    onRenameConv: renameConv,
  };

  return (
    <div className={isDark ? "dark" : ""}>
      <div className="w-screen h-screen overflow-hidden flex bg-background text-foreground relative"
        style={{ fontFamily: "Inter,sans-serif", transition: "background-color 0.3s,color 0.3s" }}>

        {/* Watermark — sits at z-0, everything else is above */}
        <BackgroundWatermark isDark={isDark}/>

        <AnimatePresence>{loading && <LoadingScreen onDone={() => setLoading(false)}/>}</AnimatePresence>

        {/* Desktop sidebar */}
        <AnimatePresence initial={false}>
          {sidebarOpen && (
            <motion.div key="sb" initial={{ width: 0, opacity: 0 }} animate={{ width: 264, opacity: 1 }} exit={{ width: 0, opacity: 0 }}
              transition={{ type: "spring", damping: 30, stiffness: 290 }}
              className="hidden lg:flex flex-col border-r border-border overflow-hidden flex-shrink-0 relative z-10" style={{ minWidth: 0 }}>
              <Sidebar {...sbProps}/>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Mobile overlay */}
        <AnimatePresence>
          {mobileSidebar && (<>
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              onClick={() => setMobileSidebar(false)} className="lg:hidden fixed inset-0 bg-black/55 z-40 backdrop-blur-sm"/>
            <motion.div initial={{ x: -264 }} animate={{ x: 0 }} exit={{ x: -264 }}
              transition={{ type: "spring", damping: 30, stiffness: 290 }}
              className="lg:hidden fixed left-0 top-0 bottom-0 w-[264px] border-r border-border z-50 overflow-hidden">
              <Sidebar {...sbProps} onMobileClose={() => setMobileSidebar(false)}/>
            </motion.div>
          </>)}
        </AnimatePresence>

        {/* Main area */}
        <RPCtx.Provider value={item => setRightPanel(item)}>
          <div className="flex-1 flex flex-col min-w-0 overflow-hidden relative z-10">

            {/* Header — matches reference */}
            <header className="h-14 flex-shrink-0 flex items-center gap-3 px-4 border-b border-border bg-background">
              <button onClick={() => { setSidebarOpen(o => !o); setMobileSidebar(o => !o); }}
                className="p-2 rounded-lg hover:bg-secondary text-muted-foreground hover:text-foreground transition-colors">
                <Menu className="w-4 h-4"/>
              </button>
              <div className="flex items-center gap-2.5">
                <img src={vajraLogo} alt="Vajra OT Logo" className="w-5 h-5 rounded object-cover flex-shrink-0" />
                <span className="text-sm font-semibold text-foreground hidden sm:block">OT Security Assessment Console</span>
                <span className="text-sm font-semibold text-foreground sm:hidden">Vajra OT</span>
              </div>
              <div className="flex-1"/>
              

              {/* Mute Notifications Toggle */}
              <button 
                onClick={() => setIsMuted(o => !o)}
                className={`flex items-center gap-1.5 text-[11px] px-3 py-1.5 rounded-full border transition-all cursor-pointer font-bold mr-2 ${
                  isMuted 
                    ? "border-zinc-500/30 bg-zinc-500/10 text-zinc-400 hover:bg-zinc-500/20" 
                    : "border-amber-500/30 bg-amber-500/10 text-amber-400 hover:bg-amber-500/20"
                }`}
                title={isMuted ? "Unmute alerts" : "Mute alerts"}
              >
                {isMuted ? (
                  <>
                    <BellOff className="w-3.5 h-3.5"/> <span>Muted</span>
                  </>
                ) : (
                  <>
                    <Bell className="w-3.5 h-3.5 text-amber-400"/> <span>Mute</span>
                  </>
                )}
              </button>

              {/* Simulation Lab Dropdown Controls */}
              <div className="relative">
                <button 
                  onClick={() => setShowSimControls(o => !o)}
                  className="flex items-center gap-1.5 text-[11px] px-3 py-1.5 rounded-full border border-blue-500/30 bg-blue-500/10 text-blue-400 hover:bg-blue-500/20 font-bold transition-all cursor-pointer"
                >
                  <FlaskConical className="w-3.5 h-3.5 animate-pulse"/> 🧪 Simulation Lab
                </button>
                
                {showSimControls && (
                  <div className="absolute right-0 mt-2 w-72 bg-card border border-border rounded-xl shadow-xl z-[999] p-4 space-y-4">
                    <div className="flex items-center justify-between border-b border-border pb-2">
                      <p className="text-[10px] font-bold text-foreground uppercase tracking-wider">Simulation Lab Controls</p>
                      <button onClick={() => setShowSimControls(false)} className="text-muted-foreground hover:text-foreground text-[10px] font-bold">✕</button>
                    </div>

                    {/* Cyber Threats */}
                    <div className="space-y-1.5">
                      <p className="text-[9px] font-bold text-muted-foreground tracking-wider uppercase">Cyber Risk Simulation</p>
                      <button 
                        onClick={() => { triggerSimulatedThreat(); setShowSimControls(false); }}
                        className="w-full flex items-center justify-start gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-red-500/10 border border-red-500/20 text-red-400 hover:bg-red-500/20 transition-all text-left cursor-pointer"
                      >
                        <ShieldAlert className="w-4 h-4 text-red-400"/> Trigger Cyber Incident
                      </button>
                    </div>

                    {/* Inject Vulnerabilities */}
                    <div className="space-y-1.5">
                      <p className="text-[9px] font-bold text-muted-foreground tracking-wider uppercase">Vulnerability Simulation</p>
                      <button 
                        onClick={() => {
                          const newCVE = {
                            id: "finding-sim-" + Date.now(),
                            asset_id: "asset-001",
                            finding_type: "vulnerability",
                            severity: "Critical",
                            title: "CVE-2026-9999: Modbus TCP Memory Exhaustion Denial of Service",
                            description: "A vulnerability in Modbus daemon handling malformed packets permits a remote attacker to crash the controller core.",
                            evidence: "Vulnerability injected via Simulation Lab Controls.",
                            cve: "CVE-2026-9999",
                            cvss_score: 9.8,
                            last_seen: new Date().toISOString(),
                            device: "SIMATIC S7-1200 / OpenPLC"
                          };
                          setVulnerabilities(prev => [newCVE, ...prev]);
                          setShowSimControls(false);
                          
                          // Show incident toast
                          setActiveToast({
                            sev: "critical",
                            msg: "🚨 New Vulnerability Injected: CVE-2026-9999 on Conveyor PLC!",
                            desc: "CVE-2026-9999: Modbus TCP Memory Exhaustion Denial of Service added to findings database.",
                            time: "Just now",
                            target: "Conveyor PLC"
                          });
                          setTimeout(() => setActiveToast(null), 6000);
                        }}
                        className="w-full flex items-center justify-start gap-2 px-3 py-2 rounded-lg text-[11px] font-semibold bg-amber-500/10 border border-amber-500/20 text-amber-400 hover:bg-amber-500/20 transition-all text-left cursor-pointer"
                      >
                        <AlertOctagon className="w-4 h-4 text-amber-400"/> Inject CVE-2026 Vulnerability
                      </button>
                    </div>

                    {/* Device Status Controls */}
                    <div className="space-y-1.5">
                      <p className="text-[9px] font-bold text-muted-foreground tracking-wider uppercase">Active Device Status (On/Off)</p>
                      {(showDemo ? DEMO_ASSETS : (enrichedAssets.length > 0 ? enrichedAssets : discoveredDevices)).length === 0 ? (
                        <p className="text-[11px] text-muted-foreground italic">No active assets scanned yet. Run a discovery scan first.</p>
                      ) : (
                        <div className="max-h-36 overflow-y-auto space-y-1 pr-1">
                          {(showDemo ? DEMO_ASSETS : (enrichedAssets.length > 0 ? enrichedAssets : discoveredDevices)).map((d, i) => {
                            const isOffline = d.status === "inactive" || d.status === "offline";
                            return (
                              <div key={i} className="flex items-center justify-between px-2.5 py-1.5 rounded-lg border border-border bg-secondary/30">
                                <span className="text-[11px] font-bold text-foreground/80 truncate max-w-[140px]">{d.hostname || d.name}</span>
                                <button
                                  onClick={() => toggleDeviceStatus(d.hostname || d.name)}
                                  className={`px-2 py-0.5 rounded text-[10px] font-bold border transition-colors cursor-pointer ${
                                    isOffline 
                                      ? "bg-red-500/10 text-red-400 border-red-500/30 hover:bg-red-500/20" 
                                      : "bg-green-500/10 text-green-400 border-green-500/30 hover:bg-green-500/20"
                                  }`}
                                >
                                  {isOffline ? "OFFLINE" : "ONLINE"}
                                </button>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* LLM / Offline Mode Status Indicator */}
              <div 
                title="Routing Mode (LLM or Offline Keyword Matcher)"
                className={`hidden md:flex items-center gap-1.5 text-[11px] px-2.5 py-1.5 rounded-full border font-medium transition-all ${
                  useLLM
                    ? "bg-purple-500/10 text-purple-400 border-purple-500/30"
                    : "bg-slate-500/10 text-slate-400 border-slate-500/30"
                }`}
              >
                <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${useLLM ? "bg-purple-400 animate-pulse" : "bg-slate-500"}`}/>
                {useLLM ? "🤖 LLM Mode" : "⌨️ Offline Mode"}
              </div>

              {/* Mock Fallback/Physical Toggle Status Indicator */}
              <button 
                onClick={() => setIsMockFallback(prev => !prev)}
                title="Toggles simulated fallback versus physical testbed connection"
                className={`hidden md:flex items-center gap-1.5 text-[11px] px-2.5 py-1.5 rounded-full border font-medium transition-all cursor-pointer ${
                  !isMockFallback
                    ? "bg-green-500/10 text-green-400 border-green-500/30 hover:bg-green-500/20"
                    : "bg-amber-500/10 text-amber-500 border-amber-500/25 hover:bg-amber-500/20"
                }`}
              >
                <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${!isMockFallback ? "bg-green-400 animate-pulse" : "bg-amber-500"}`}/>
                {!isMockFallback ? "Physical Testbed Active" : "Simulated Fallback Mode"}
              </button>

              {/* API status badge — click to toggle / retry */}
              <button onClick={() => { if (!apiOnline) connectWS(); }}
                className={`flex items-center gap-1.5 text-[12px] px-3 py-1.5 rounded-full border font-medium transition-all ${
                  apiOnline
                    ? "bg-green-500/10 text-green-400 border-green-500/30 cursor-default"
                    : "bg-red-500/10 text-red-400 border-red-500/30 hover:bg-red-500/20 cursor-pointer"
                }`}>
                <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${apiOnline ? "bg-green-400 animate-pulse" : "bg-red-400"}`}/>
                {apiOnline ? "API Connected" : "API Offline (Retry)"}
              </button>
              <button onClick={() => setIsDark(d => !d)}
                className="p-2 rounded-lg hover:bg-secondary text-muted-foreground hover:text-foreground transition-colors ml-1">
                {isDark ? <Sun className="w-4 h-4"/> : <Moon className="w-4 h-4"/>}
              </button>
            </header>

            {/* Page content + right panel */}
            <div className="flex-1 flex overflow-hidden min-h-0">
              <div className="flex-1 flex flex-col overflow-hidden min-w-0">
                <AnimatePresence mode="wait">
                  {currentPage === "dashboard" && (
                    <motion.div key="dashboard" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}
                      className="flex-1 flex flex-col overflow-hidden">
                      <DashboardPage 
                        isDark={isDark} 
                        discoveredDevices={discoveredDevices} 
                        enrichedAssets={enrichedAssets} 
                        vulnerabilities={vulnerabilities}
                        viewMode={viewMode}
                        setViewMode={setViewMode}
                      />
                    </motion.div>
                  )}
                  {currentPage === "chat" && (
                    <motion.div key="chat" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}
                      className="flex-1 flex flex-col overflow-hidden">
                      <ChatArea 
                        messages={messages} 
                        isTyping={isTyping} 
                        onSend={send} 
                        onAuthResponse={handleAuthResponse}
                        discoveredDevices={discoveredDevices}
                        enrichedAssets={enrichedAssets}
                        vulnerabilities={vulnerabilities}
                        recommendations={recommendations}
                        selectedModel={selectedModel}
                        setSelectedModel={setSelectedModel}
                        onStop={stopGeneration}
                        onRegenerate={handleRegenerate}
                      />
                    </motion.div>
                  )}
                  {currentPage === "topology" && (
                    <motion.div key="topology" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}
                      className="flex-1 flex flex-col overflow-hidden">
                      <TopologyPage 
                        assets={showDemo ? DEMO_ASSETS : (enrichedAssets.length > 0 ? enrichedAssets : discoveredDevices)} 
                        viewMode={viewMode}
                      />
                    </motion.div>
                  )}
                  {currentPage === "vulndb" && (
                    <motion.div key="vulndb" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }}
                      className="flex-1 flex flex-col overflow-hidden">
                      <VulnDbPage 
                        findings={vulnerabilities} 
                        assets={showDemo ? DEMO_ASSETS : (enrichedAssets.length > 0 ? enrichedAssets : discoveredDevices)} 
                        viewMode={viewMode}
                      />
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              <AnimatePresence>
                {rightPanel && <RightPanel key="rp" item={rightPanel} onClose={() => setRightPanel(null)}/>}
              </AnimatePresence>
            </div>
          </div>
        </RPCtx.Provider>

        {/* Real-time Cyber Risk Toast Alert */}
        <AnimatePresence>
          {activeToast && !isMuted && (
            <motion.div 
              initial={{ opacity: 0, y: 50, scale: 0.9 }} 
              animate={{ opacity: 1, y: 0, scale: 1 }} 
              exit={{ opacity: 0, y: 20, scale: 0.95 }}
              className="fixed bottom-6 right-6 z-[999] w-85 bg-[#1F0A0A] border-2 border-red-500/80 rounded-2xl p-4.5 shadow-2xl backdrop-blur-lg"
              style={{ boxShadow: "0 20px 25px -5px rgba(0, 0, 0, 0.7), 0 10px 10px -5px rgba(0, 0, 0, 0.7)" }}
            >
              <div className="flex items-start gap-3.5">
                <div className="w-9 h-9 rounded-xl bg-red-500/20 flex items-center justify-center flex-shrink-0 animate-pulse border border-red-500/40">
                  <ShieldAlert className="w-4.5 h-4.5 text-red-400"/>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-extrabold text-red-400 tracking-widest uppercase">REALTIME CYBER RISK DETECTED</span>
                    <button onClick={() => setActiveToast(null)} className="text-red-300 hover:text-white text-[11px] ml-2 cursor-pointer font-bold w-5 h-5 rounded-full hover:bg-red-500/20 flex items-center justify-center transition-colors">✕</button>
                  </div>
                  <p className="text-[13px] font-bold text-white mt-1 leading-snug">{activeToast.msg}</p>
                  <p className="text-[11.5px] text-red-100/90 mt-1.5 leading-relaxed font-medium">{activeToast.desc}</p>
                  <div className="flex items-center justify-between text-[10px] text-red-200/80 pt-2 mt-2.5 border-t border-red-500/25">
                    <span>Target: <strong className="text-white font-semibold">{activeToast.target}</strong></span>
                    <span className="font-mono">{activeToast.time}</span>
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

      </div>
    </div>
  );
}
