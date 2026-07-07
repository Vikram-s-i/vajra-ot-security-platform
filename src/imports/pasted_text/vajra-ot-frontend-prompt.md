Vajra-OT Frontend Build Prompt

## Role & Context
You are building the frontend for **Vajra-OT**, a conversational AI security assistant for OT (Operational Technology) / industrial-control-system environments. The product performs OT network discovery, asset identification, protocol detection, process intelligence, vulnerability assessment, severity classification, and AI-generated remediation recommendations — delivered through a chat-style interface.

**Visual benchmark:** the UI should read as enterprise-grade security software — comparable to CrowdStrike Falcon, Microsoft Defender, Palo Alto Cortex, Darktrace, Splunk Enterprise Security, and SentinelOne. Trustworthy, technical, precise. Not a generic chatbot skin.

## Tech Stack (required)
- React + TailwindCSS
- shadcn/ui component primitives
- Framer Motion for animation
- lucide-react for icons
- Inter or Geist for typography
- Fully responsive: desktop, laptop, tablet, mobile — no overflow, no clipped elements, no broken layouts at any breakpoint

## Design System

### Light Theme
| Token | Value |
|---|---|
| Background | White |
| Accent style | Soft blue / Azure |
| Borders | Light gray |
| Shadows | Soft, low-opacity |
| Primary | `#3B82F6` |
| Secondary | `#60A5FA` |
| Accent | `#0EA5E9` |

### Dark Theme
- Deep gray background (not pure black)
- Blue highlights, cyan accents
- High text/background contrast for readability
- Subtle glow effects on interactive/active elements (avoid overuse — reserve for status indicators, active nav, critical alerts)

### Theme Switching
- Animated, smooth transition between themes (no jarring flash)
- Toggle lives in the sidebar

## Branding
Replace all placeholder/generic AI branding with the **Vajra-OT logo**, consistently applied across:
- Sidebar header
- Chat header
- Welcome/landing screen
- Loading screen
- Empty states
- Browser favicon
- Settings panel
- Reports/export views

## Layout Architecture
Enterprise app shell with four regions:
1. **Left Sidebar** — collapsible, smooth animation on collapse/expand
2. **Top Navigation**
3. **Main Chat Area** — primary workspace
4. **Right Context Panel** — optional, for surfacing scan/device/vuln detail without leaving the chat

All regions must respect the layout at every breakpoint — fix/avoid: overflow, inconsistent padding, misaligned cards, unwanted scrollbars, mobile breakage.

### Sidebar Contents
- Vajra-OT logo
- "New Chat" action
- Conversation history, split into **Pinned** and **Recent**
- Theme toggle
- Settings
- Help
- About

## Welcome Screen
- Large Vajra-OT logo
- Headline: **"AI-Powered OT Security Assistant"**
- Subtitle describing the platform's purpose
- Suggested-prompt cards (clickable), e.g.:
  - Scan my OT Network
  - Discover Connected Assets
  - Identify PLC Devices
  - Find Vulnerabilities
  - Show Industrial Topology
  - Generate Recommendations
- Subtle animated cybersecurity-themed illustration (background or hero element — restrained, not distracting)

## Chat Interface
ChatGPT/Claude/Copilot-caliber interaction quality:
- Rounded message bubbles
- Streaming response animation + typing indicator
- Skeleton loading states
- Auto-scroll to latest message
- Markdown rendering
- Copy button, regenerate button, timestamps per message
- Smooth enter/exit animations on new messages

### Response Formatting Rule (critical)
**AI responses must never render as plain paragraphs.** Every response renders as structured UI using the appropriate component from: cards, tables, bullet/numbered lists, badges, alerts, code blocks, expandable/accordion sections, progress indicators, status pills.

## Domain-Specific Result Views

**Discovery Results**
- Network-wide summary stats at the top of the result set
- Per-device cards showing: Device Name, IP Address, Vendor, Model, Firmware, Protocol, Status, Criticality

**Asset / Device Identification**
- Card per asset with: device icon, Vendor, Model, Firmware, Function, Industrial Role, Criticality, Network Segment

**Protocol Detection**
- Protocol badges (Modbus, OPC-UA, MQTT, PROFINET, EtherNet/IP, etc.), each showing Port, Security Status, Connected Devices count

**Vulnerability Assessment**
- Premium card per finding with: Severity Badge, CVE ID, Affected Device, CVSS Score, Description, Risk, Evidence, Mitigation, Estimated Fix Time
- Severity color coding: Critical = red, High = orange, Medium = yellow, Low = blue

**AI Recommendations**
- Action card per recommendation with: Priority, Estimated Time, Difficulty, Risk Reduction, Steps, Business Impact, and actionable buttons (e.g., "Apply," "Assign," "Export")

## Component Library
Build on shadcn/ui primitives — Cards, Dialogs, Tabs, Accordions, Tables, Tooltips, Badges, Alerts, Progress bars, Skeleton loaders — and keep one consistent design language across all of them (spacing scale, radius, shadow depth, type scale).

## Animation Spec (Framer Motion)
Fade, slide, scale, hover-lift, card enter/exit transitions, typing indicator, network-scan progress animation, generic progress animations, loading shimmer, theme-transition animation. Animations should feel premium and restrained — not decorative for its own sake.

## Definition of Done
- [ ] Both themes fully implemented with animated switching
- [ ] Vajra-OT branding present in all listed locations
- [ ] Sidebar, top nav, chat area, and optional context panel all functional and responsive
- [ ] Welcome screen with suggested prompts implemented
- [ ] Chat responses always render as structured components, never raw paragraphs
- [ ] All five result-type views (Discovery, Asset ID, Protocol, Vulnerability, Recommendations) implemented per spec above
- [ ] No layout breakage, overflow, or clipping at desktop/laptop/tablet/mobile widths
- [ ] Feels demo-ready for an enterprise client walkthrough of the workflow: Network Discovery → Asset Identification → Protocol Detection → Vulnerability Assessment → AI Recommendations