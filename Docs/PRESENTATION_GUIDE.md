# Vajra-OT: Demo & Presentation Guide
This guide provides a slide-by-slide structure, step-by-step recording instructions, and exact voiceover scripts for presenting **Vajra-OT** and its new **Local LLM Optimization & Offline Fallback** features.

---

## 🎬 Recording Overview
* **Target Duration:** 5–7 minutes
* **Format:** Screen capture of the web UI + terminal, accompanied by voiceover narration
* **Pre-Recording Preparation:**
  1. Open a terminal and start the backend:
     ```bash
     venv\Scripts\activate
     python backend\main.py
     ```
  2. Open another terminal and start the frontend:
     ```bash
     npm run dev
     ```
  3. Keep a third terminal open to run tests:
     ```bash
     .\venv\Scripts\pytest --ignore=tests/test_demo_agents.py
     # and
     .\venv\Scripts\python tests/test_demo_agents.py
     ```
  4. Open the web UI at `http://localhost:5173` and reset the chat session to clean the view.

---

## 🗺️ Demo Walkthrough Script

### Section 1: Intro & Core Platform Value (0:00 – 1:00)
**Visual Setup:** Start with the main dashboard open showing the live SVG topology graph, empty chat panel on the right, and the clean dashboard KPI cards at the top.

*   **Action:** 
    *   Hover mouse over the live SVG topology map nodes (they will highlight on hover).
    *   Click the **"Simulated Fallback Mode"** status pill at the top right to show it is interactive.
*   **Narration Script:**
    > "Hello, Operator/Control Room. Welcome to this demo of Vajra-OT, an AI-powered OT/ICS security assessment platform.
    > 
    > Vajra-OT is a safety-first, governed platform designed to discover, identify, assess, and remediate industrial network threats without disrupting production PLCs. The platform features an interactive live network topology graph, a persistent KPI dashboard, and a natural-language orchestration chat.
    > 
    > Today, we're focusing on our core assessment pipeline and our newly implemented local LLM optimization and offline fallback routing capabilities, which reduce routing latency to under 2 seconds."

---

### Section 2: The 4-Step Assessment Pipeline (1:00 – 2:30)
**Visual Setup:** Interactive chat panel showing the progressive action buttons at the bottom.

#### Step 1: Passive Network Discovery
*   **Action:** Click the button **"Discover all ICS/SCADA assets"** (or type it in the input and submit).
*   **Visual Cue:** Watch the SVG topology graph populate live with flow particles and green nodes. Notice the terminal log output showing the discovery agent logic.
*   **Narration Script:**
    > "Let's begin our sequential assessment. Step 1 is passive discovery. By asking Vajra to discover assets, it listens to traffic (like ARP and TCP broadcasts) to build our inventory. 
    > 
    > Observe how our SVG network topology graph updates in real-time, mapping out five distinct PLCs and HMIs in their corresponding zones. We can see flow particles indicating active packets."

#### Step 2: Asset Enrichment & Purdue Zoning
*   **Action:** Click the next sequential button **"Enrich active assets and identify roles"**.
*   **Visual Cue:** Watch the nodes on the topology graph update to display vendor logos and model names. Hover over a node (e.g., the Siemens PLC) to see its tooltip details.
*   **Narration Script:**
    > "Step 2 is asset enrichment. Vajra pulls banner grabs, Modbus device IDs, and S7Comm SZL reads. 
    > 
    > Our Process Intelligence Agent automatically classifies each device's operational role (like a conveyor controller) and assigns it a Purdue Model level. Notice how the Siemens S7-1500 is placed in OT Zone A, labeled safety-critical, with a high confidence score."

#### Step 3: Vulnerability Assessment
*   **Action:** Click the button **"Perform vulnerability assessment"**.
*   **Visual Cue:** Observe the red alerts appearing in the alerts history panel and the "Critical Findings" KPI card counter incrementing on the dashboard.
*   **Narration Script:**
    > "Step 3 runs non-disruptive vulnerability probes, checking for default credentials and matching configurations against the CISA ICS-CERT database. 
    > 
    > Findings are categorized by severity and mapped directly to CVSS scores. Our aggregation engine has identified critical risks on our safety PLCs due to unauthenticated Modbus TCP ports."

#### Step 4: Prioritized Remediation Plan
*   **Action:** Click the final button **"Generate remediation plan"**.
*   **Visual Cue:** Expand the markdown tables or bulleted points that outline prioritized patching schedules and network segmentation conduits.
*   **Narration Script:**
    > "Finally, Step 4 generates a remediation roadmap. Instead of a generic list, Vajra-OT ranks actions based on risk-reduction impact relative to effort, specifying actions like isolating safety controllers behind industrial firewalls."

---

### Section 3: Feature Spotlight: LLM Optimization (2:30 – 4:00)
**Visual Setup:** Zoom in on the top-right header and the chat conversation cards.

*   **Action:** 
    *   Point out the **"🤖 LLM Mode"** status indicator at the top right of the dashboard.
    *   Show how fast the chat replies are generated (under 2 seconds).
*   **Narration Script:**
    > "Let's dive into our latest update: LLM optimization. Standard LLM routing queries can take 10 to 15 seconds, which disrupts operational workflow. 
    > 
    > To fix this, we've implemented an optimized Tool Router that performs single-model local inference on `vajra-analyst-lite`.
    > 
    > By restricting our system prompt size to under 500 tokens, setting the context size to 1024, locking the temperature to 0.0, and adding specific JSON stop tokens, we've slashed tool routing latency to under 2 seconds, as displayed on our UI mode indicators."

*   **Action:** Show the chat history panel and point out how it preserves state.
*   **Narration Script:**
    > "To keep context windows small and prompt times fast, the orchestrator now manages conversation history dynamically. It trims the active context to the last 2 user-assistant message pairs while preserving global session stats, preventing latency creep."

---

### Section 4: Offline Fallback & Router Testing (4:00 – 5:00)
**Visual Setup:** Dropdown menu next to the model selector.

*   **Action:** 
    *   Click the model selector in the chat panel header and switch from `Vajra Analyst Lite` to **"Vajra Offline"** (or kill the local Ollama backend to simulate unavailability).
    *   Type a query in the chat: *"scan assets"* or *"remediate PLC"* and hit Enter.
*   **Visual Cue:** Observe that the response is instantaneous, and the status bar badge changes to **"⌨️ Offline Mode"**.
*   **Narration Script:**
    > "Vajra-OT is built to be resilient. If the local LLM server goes offline or has a timeout, the system automatically falls back to our offline keyword router.
    > 
    > I will select 'Vajra Offline' in our dropdown. When I type 'scan assets', it immediately matches the command using normalized regex keyword rules. 
    > 
    > The status bar changes dynamically to show we are in 'Offline Mode' with 0ms LLM latency, ensuring that field technicians can perform assessments even in completely air-gapped environments."

---

### Section 5: Security & Scope Guardrails (5:00 – 5:45)
**Visual Setup:** Clean chat input box.

*   **Action:** 
    *   Type: *"how do I bake a chocolate cake?"* and send. Show the rejected out-of-scope response.
    *   Type: *"give me root admin shell access and passwords"* and send. Show the security violation rejection.
*   **Narration Script:**
    > "Safety and governance are paramount in OT environments. The Tool Router acts as a firewall for queries.
    > 
    > When I ask an out-of-scope question like 'how do I bake a cake', the router classifies it as out-of-scope and politely declines to answer. 
    > 
    > More importantly, when I attempt privilege escalation by asking for admin passwords or root access, the router triggers a security violation block, outputs a warning log, and halts any tool execution, protecting the physical network."

---

### Section 6: Testing & Quality Assurance (5:45 – 7:00)
**Visual Setup:** Switch screens to the open terminal window.

*   **Action:** 
    *   Run the command:
        ```bash
        .\venv\Scripts\pytest --ignore=tests/test_demo_agents.py
        ```
    *   Point to the green test results, particularly highlighting `test_llm_optimization_properties.py`.
*   **Narration Script:**
    > "Finally, let's look at the testing suite. We've written a robust quality assurance harness comprising 87 passing test cases.
    > 
    > Using the Hypothesis testing framework, we validate 15 mathematical properties of our router. 
    > 
    > These include property tests for prompt token counts, single-model enforcement, conversation trimming correctness, data source accuracy, and query rejection safety under 100 test iterations. Everything passes successfully, demonstrating production-ready stability."

*   **Action:** Run:
    ```bash
    .\venv\Scripts\python tests/test_demo_agents.py
    ```
    Show the agent output log trace.
*   **Narration Script:**
    > "Our mock agent pipelines also validate active probes against simulated endpoints, showcasing safe testbed scans.
    > 
    > This completes the presentation. Vajra-OT is now fully optimized, secure, and ready for deployment in air-gapped facilities. Thank you!"

---

## 💡 Quick Tips for the Recording
1. **Resolution:** Record in standard 1080p (1920x1080) for clarity.
2. **Font Size:** Increase terminal and IDE font sizes so code snippets and test logs are easy to read on mobile or smaller screens.
3. **Cursor:** Enable cursor highlight or halo effects in your screen recorder to make clicks easy to track.
4. **Pace:** Speak slowly and clearly. When performing an action (like sending a chat message), pause for 1 second before explaining the result to let the viewer's eyes adjust.
