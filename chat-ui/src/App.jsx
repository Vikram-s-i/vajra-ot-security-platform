import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { 
  Shield, 
  Cpu, 
  RefreshCw, 
  Send, 
  Terminal, 
  AlertTriangle, 
  CheckCircle, 
  XCircle, 
  Layers, 
  Database,
  Network,
  Clock,
  ExternalLink
} from 'lucide-react';

function App() {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [wsStatus, setWsStatus] = useState('connecting'); // connecting, connected, disconnected
  const [currentStatus, setCurrentStatus] = useState(null); // active background agent state
  const [isTyping, setIsTyping] = useState(false);
  const [showAuthGate, setShowAuthGate] = useState(null); // details of active auth request
  
  const ws = useRef(null);
  const chatFeedRef = useRef(null);
  const textareaRef = useRef(null);

  // Initialize WebSocket connection
  const connectWs = () => {
    setWsStatus('connecting');
    console.log("Connecting to Vajra-OT Chat Backend...");
    
    // Connect to local backend
    const socket = new WebSocket('ws://127.0.0.1:8000/api/v1/chat');
    ws.current = socket;

    socket.onopen = () => {
      setWsStatus('connected');
      console.log("WebSocket connected.");
    };

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      console.log("WS Event Received:", data);
      
      if (data.type === 'status') {
        setCurrentStatus(data);
        setIsTyping(true);
        // Add status change notification to logs
        setMessages((prev) => [...prev, {
          id: Date.now() + Math.random(),
          sender: 'system_log',
          agent: data.agent,
          text: data.message
        }]);
      } 
      else if (data.type === 'chunk') {
        setIsTyping(false);
        setCurrentStatus(null);
        setMessages((prev) => {
          // Check if the last message was also an agent text chunk to concatenate
          const lastMsg = prev[prev.length - 1];
          if (lastMsg && lastMsg.sender === 'agent' && lastMsg.type === 'text') {
            const updated = [...prev];
            updated[updated.length - 1] = {
              ...lastMsg,
              text: lastMsg.text + "\n" + data.text
            };
            return updated;
          } else {
            return [...prev, {
              id: Date.now(),
              sender: 'agent',
              type: 'text',
              text: data.text
            }];
          }
        });
      } 
      else if (data.type === 'auth_request') {
        setIsTyping(false);
        setCurrentStatus(null);
        setShowAuthGate(data.message);
        setMessages((prev) => [...prev, {
          id: Date.now(),
          sender: 'agent',
          type: 'auth_prompt',
          text: data.message
        }]);
      } 
      else if (data.type === 'device_cards') {
        setIsTyping(false);
        setCurrentStatus(null);
        setMessages((prev) => [...prev, {
          id: Date.now(),
          sender: 'agent',
          type: 'devices',
          devices: data.devices
        }]);
      }
      else if (data.type === 'device_functionality_cards') {
        setIsTyping(false);
        setCurrentStatus(null);
        setMessages((prev) => [...prev, {
          id: Date.now(),
          sender: 'agent',
          type: 'functionality',
          devices: data.devices
        }]);
      }
      else if (data.type === 'vulnerability_cards') {
        setIsTyping(false);
        setCurrentStatus(null);
        setMessages((prev) => [...prev, {
          id: Date.now(),
          sender: 'agent',
          type: 'vulnerabilities',
          findings: data.findings
        }]);
      }
      else if (data.type === 'recommendation_cards') {
        setIsTyping(false);
        setCurrentStatus(null);
        setMessages((prev) => [...prev, {
          id: Date.now(),
          sender: 'agent',
          type: 'recommendations',
          recommendations: data.recommendations
        }]);
      }
    };

    socket.onclose = () => {
      setWsStatus('disconnected');
      console.log("WebSocket closed.");
    };

    socket.onerror = (err) => {
      console.error("WS Error:", err);
      setWsStatus('disconnected');
    };
  };

  useEffect(() => {
    connectWs();
    return () => {
      if (ws.current) ws.current.close();
    };
  }, []);

  // Scroll to bottom whenever messages list grows
  useEffect(() => {
    if (chatFeedRef.current) {
      chatFeedRef.current.scrollTop = chatFeedRef.current.scrollHeight;
    }
  }, [messages, isTyping, currentStatus]);

  // Handle auto-resizing text area
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight - 12}px`;
    }
  }, [inputText]);

  // Send message to socket
  const sendMessage = (textToSend) => {
    const text = textToSend || inputText;
    if (!text.trim() || wsStatus !== 'connected') return;

    // Append user message to history
    setMessages((prev) => [...prev, {
      id: Date.now(),
      sender: 'user',
      type: 'text',
      text: text
    }]);

    // Send payload
    ws.current.send(JSON.stringify({ message: text }));
    
    if (!textToSend) setInputText('');
    setIsTyping(true);
  };

  // Handle pressing Enter (Send) and Shift+Enter (Newline)
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Handle approving or denying the active scan authorization
  const handleAuthAction = (approved) => {
    setShowAuthGate(null);
    sendMessage(approved ? "approve" : "deny");
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <img src="/Vajra-OT.png" alt="Vajra-OT Logo" style={{ width: 28, height: 28, objectFit: 'contain' }} />
          <h2>VAJRA-OT</h2>
        </div>
        
        <div className="sidebar-content">
          <div className="sidebar-section">
            <h3>OT Assessment Suite</h3>
            <a href="#" className="sidebar-nav-item active">
              <Terminal size={18} />
              <span>Threat Assessment Chat</span>
            </a>
            <a href="#" className="sidebar-nav-item">
              <Network size={18} />
              <span>Asset Topology</span>
            </a>
            <a href="#" className="sidebar-nav-item">
              <Database size={18} />
              <span>Vulnerability Database</span>
            </a>
          </div>

          <div className="sidebar-section">
            <h3>Target Environment</h3>
            <div style={{ padding: '0 12px', fontSize: '0.8rem', color: '#64748b', lineHeight: '1.5' }}>
              <p style={{ marginBottom: '8px', color: '#94a3b8', fontWeight: 500 }}>ICS Test Environment</p>
              <p style={{ marginBottom: '6px' }}><strong>Scope:</strong> 127.0.0.1</p>
              <p style={{ marginBottom: '6px' }}><strong>Modbus TCP:</strong> 5020</p>
              <p style={{ marginBottom: '6px' }}><strong>S7Comm:</strong> 1020</p>
              <p><strong>HMI HTTP:</strong> 8080</p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Console Feed */}
      <main className="main-content">
        {/* Top Header Bar */}
        <header className="topbar">
          <div className="topbar-title">
            <Layers size={18} style={{ color: '#3b82f6' }} />
            <h1>OT Security Assessment Console</h1>
          </div>

          <div className="flex items-center gap-4" style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
            {wsStatus === 'connected' ? (
              <span className="status-badge">
                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#10b981', display: 'inline-block' }}></span>
                Core API Connected
              </span>
            ) : wsStatus === 'connecting' ? (
              <span className="status-badge disconnected" style={{ color: '#f59e0b', borderColor: 'rgba(245,158,11,0.2)', backgroundColor: 'rgba(245,158,11,0.1)' }}>
                <RefreshCw size={12} className="animate-spin" style={{ animation: 'spin 1.5s linear infinite' }} />
                Connecting API...
              </span>
            ) : (
              <button onClick={connectWs} className="status-badge disconnected" style={{ cursor: 'pointer' }}>
                <XCircle size={12} />
                API Offline (Retry)
              </button>
            )}
          </div>
        </header>

        {/* Conversation Thread */}
        <div className="chat-feed-container" ref={chatFeedRef}>
          {messages.length === 0 && (
            <div style={{ margin: 'auto', maxWidth: '600px', textAlign: 'center', color: '#94a3b8', padding: '40px 20px' }}>
              <img src="/Vajra-OT.png" alt="Vajra-OT Logo" style={{ width: 72, height: 72, objectFit: 'contain', margin: '0 auto 20px auto' }} />
              <h2 style={{ fontFamily: 'Outfit', fontWeight: 600, color: '#f8fafc', marginBottom: '12px', fontSize: '1.5rem' }}>
                Vajra-OT Security Analyst
              </h2>
              <p style={{ fontSize: '0.95rem', color: '#64748b', lineHeight: '1.7', marginBottom: '16px' }}>
                Industrial Control Systems (ICS/SCADA) threat assessment and vulnerability analysis platform.
              </p>
              <p style={{ fontSize: '0.85rem', color: '#475569', lineHeight: '1.6' }}>
                Specialized in OT protocol reconnaissance, asset profiling, risk prioritization, and operational-safety-aware remediation planning.
              </p>
              <div style={{ marginTop: '24px', padding: '16px', background: 'rgba(59, 130, 246, 0.05)', border: '1px solid rgba(59, 130, 246, 0.15)', borderRadius: '8px' }}>
                <p style={{ fontSize: '0.8rem', color: '#94a3b8', margin: 0 }}>
                  <span style={{ color: '#3b82f6', fontWeight: 600 }}>✓</span> Passive & authorized active reconnaissance
                  <span style={{ margin: '0 8px', color: '#334155' }}>•</span>
                  <span style={{ color: '#3b82f6', fontWeight: 600 }}>✓</span> Zero-impact protocol analysis
                  <span style={{ margin: '0 8px', color: '#334155' }}>•</span>
                  <span style={{ color: '#3b82f6', fontWeight: 600 }}>✓</span> Risk-ranked remediation
                </p>
              </div>
            </div>
          )}

          {messages.map((msg) => {
            if (msg.sender === 'system_log') {
              return (
                <div className="agent-status-card" key={msg.id}>
                  <div className="status-dot"></div>
                  <span>[<span className="agent-name">{msg.agent}</span>] {msg.text}</span>
                </div>
              );
            }

            const isUser = msg.sender === 'user';
            return (
              <div className={`chat-bubble ${isUser ? 'user' : 'agent'}`} key={msg.id}>
                <div className={`avatar ${isUser ? 'user' : 'agent'}`}>
                  {isUser ? <Cpu size={18} /> : <Shield size={18} />}
                </div>

                <div className="bubble-content">
                  <div className="bubble-sender">
                    <span>{isUser ? 'Security Operator' : 'Vajra OT Analyst'}</span>
                    <span style={{ fontSize: '0.7rem', color: '#64748b', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Clock size={10} />
                      {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>

                  {msg.type === 'text' && (
                    <div className="bubble-text-wrapper react-markdown-wrapper">
                      <ReactMarkdown>{msg.text}</ReactMarkdown>
                    </div>
                  )}

                  {msg.type === 'auth_prompt' && (
                    <div className="auth-checkpoint-card">
                      <div className="auth-checkpoint-header">
                        <AlertTriangle size={20} />
                        <h4>Active Scan Authorization Required</h4>
                      </div>
                      <p className="auth-checkpoint-desc">{msg.text}</p>
                      <div className="auth-actions">
                        <button onClick={() => handleAuthAction(true)} className="btn btn-approve">
                          <CheckCircle size={14} />
                          Authorize Active Probes
                        </button>
                        <button onClick={() => handleAuthAction(false)} className="btn btn-deny">
                          <XCircle size={14} />
                          Passive Mode Only
                        </button>
                      </div>
                    </div>
                  )}

                  {msg.type === 'devices' && (
                    <div style={{ width: '100%' }}>
                      <div className="device-cards-grid">
                        {msg.devices.map((device, idx) => (
                          <div className="device-card" key={idx}>
                            <div className="device-card-header">
                              <span className="device-title">Host Asset</span>
                              <span className="device-ip">{device.ip}</span>
                            </div>
                            <div className="device-details">
                              <div className="device-detail-row">
                                <span className="device-detail-label">Hardware MAC:</span>
                                <span className="device-detail-val">{device.mac}</span>
                              </div>
                              <div className="device-detail-row">
                                <span className="device-detail-label">Discovery Mode:</span>
                                <span className="device-detail-val" style={{ color: device.active_discovered ? '#06b6d4' : '#10b981' }}>
                                  {device.active_discovered ? 'Guarded Active' : 'Passive Listening'}
                                </span>
                              </div>
                            </div>
                            <div>
                              <span style={{ fontSize: '0.75rem', color: '#64748b', display: 'block', marginBottom: '4px' }}>Services / Protocols:</span>
                              <div className="protocol-badge-list">
                                {(device.protocols || []).map((proto, pidx) => (
                                  <span className="protocol-badge" key={pidx}>{proto}</span>
                                ))}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {msg.type === 'functionality' && (
                    <div style={{ width: '100%' }}>
                      <div className="device-cards-grid">
                        {msg.devices.map((device, idx) => (
                          <div className="device-card functionality" key={idx}>
                            <div className="device-card-header">
                              <span className="device-title">{device.hostname || device.id}</span>
                              <span className={`criticality-badge ${device.criticality.toLowerCase()}`}>
                                {device.criticality}
                              </span>
                            </div>
                            <div className="device-details">
                              <div className="device-detail-row">
                                <span className="device-detail-label">Functional Role:</span>
                                <span className="device-detail-val" style={{ color: '#06b6d4', fontWeight: 500 }}>
                                  {device.functional_role}
                                </span>
                              </div>
                              <div className="device-detail-row">
                                <span className="device-detail-label">Vendor/Model:</span>
                                <span className="device-detail-val">{device.vendor} {device.model}</span>
                              </div>
                              <div className="device-detail-row">
                                <span className="device-detail-label">Firmware:</span>
                                <span className="device-detail-val">{device.firmware_version}</span>
                              </div>
                            </div>
                            <div style={{ marginTop: '12px', fontSize: '0.85rem', color: '#cbd5e1', lineHeight: '1.5' }}>
                              {device.process_description}
                            </div>
                            <div style={{ marginTop: '8px' }}>
                              <span style={{ fontSize: '0.75rem', color: '#64748b', display: 'block', marginBottom: '4px' }}>Protocols:</span>
                              <div className="protocol-badge-list">
                                {(device.protocols || []).map((proto, pidx) => (
                                  <span className="protocol-badge" key={pidx}>{proto}</span>
                                ))}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {msg.type === 'vulnerabilities' && (
                    <div style={{ width: '100%' }}>
                      <div className="vulnerability-cards-grid">
                        {msg.findings.map((finding, idx) => (
                          <div className="vulnerability-card" key={idx}>
                            <div className="vulnerability-card-header">
                              <span className={`severity-badge ${finding.severity.toLowerCase()}`}>
                                {finding.severity}
                              </span>
                              <span className="priority-rank">Priority #{finding.priority_rank}</span>
                            </div>
                            <h4 className="vulnerability-title">{finding.title}</h4>
                            <div className="vulnerability-meta">
                              <span>Asset: {finding.asset_id}</span>
                              {finding.cve && <span className="cve-badge">{finding.cve}</span>}
                              {finding.cvss_score && <span>CVSS: {finding.cvss_score}</span>}
                            </div>
                            <p className="vulnerability-desc">{finding.description}</p>
                            <div className="vulnerability-evidence">
                              <strong>Evidence:</strong> {finding.evidence}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {msg.type === 'recommendations' && (
                    <div style={{ width: '100%' }}>
                      <div className="recommendation-cards-grid">
                        {msg.recommendations.map((rec, idx) => (
                          <div className="recommendation-card" key={idx}>
                            <div className="recommendation-header">
                              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                <span className="priority-badge">#{rec.priority_rank}</span>
                                <span className={`severity-badge ${rec.severity.toLowerCase()}`}>
                                  {rec.severity}
                                </span>
                              </div>
                              <span className="fix-hours">~{rec.estimated_hours}h</span>
                            </div>
                            
                            <h4 className="recommendation-title">{rec.action}</h4>
                            
                            <div className="recommendation-context">
                              <strong>{rec.asset_name}</strong> ({rec.asset_role}) - {rec.asset_criticality} criticality
                            </div>
                            
                            <div className="recommendation-urgency">
                              {rec.urgency}
                            </div>
                            
                            <div className="recommendation-steps">
                              <strong>Action Steps:</strong>
                              <ol>
                                {(rec.steps || []).map((step, sidx) => (
                                  <li key={sidx}>{step}</li>
                                ))}
                              </ol>
                            </div>
                            
                            <div className="recommendation-meta">
                              <div className="meta-item">
                                <strong>Tools Needed:</strong> {(rec.tools_needed || []).join(', ')}
                              </div>
                              <div className="meta-item">
                                <strong>Downtime:</strong> {rec.downtime_required ? 'Required' : 'Not Required'}
                              </div>
                              <div className="meta-item safety">
                                <strong>Safety:</strong> {rec.safety_considerations}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {/* Real-time thinking / status indicator */}
          {isTyping && currentStatus && (
            <div className="chat-bubble agent" style={{ opacity: 0.8 }}>
              <div className="avatar agent">
                <Shield size={18} className="animate-pulse" style={{ color: '#06b6d4' }} />
              </div>
              <div className="bubble-content">
                <div className="bubble-sender">
                  <span>Vajra AI Analyst</span>
                </div>
                <div className="bubble-text-wrapper" style={{ display: 'inline-block', width: 'fit-content' }}>
                  <div className="typing-dots">
                    <div className="typing-dot"></div>
                    <div className="typing-dot"></div>
                    <div className="typing-dot"></div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Input Bar Section */}
        <div className="chat-input-wrapper">
          <div className="chat-input-container">
            {/* suggestions */}
            {(() => {
              const lastMsg = messages.length > 0 ? messages[messages.length - 1] : null;
              
              if (!lastMsg) {
                return (
                  <div className="suggestions-row">
                    <button className="suggestion-chip" onClick={() => sendMessage("Scan my OT network")}>
                      🔍 Discover ICS/SCADA assets
                    </button>
                  </div>
                );
              }
              if (lastMsg.type === 'devices') {
                return (
                  <div className="suggestions-row">
                    <button className="suggestion-chip" onClick={() => sendMessage("What do these devices do?")}>
                      📊 Profile asset functions
                    </button>
                  </div>
                );
              }
              if (lastMsg.type === 'functionality') {
                return (
                  <div className="suggestions-row">
                    <button className="suggestion-chip" onClick={() => sendMessage("Any vulnerabilities?")}>
                      🛡️ Run vulnerability assessment
                    </button>
                  </div>
                );
              }
              if (lastMsg.type === 'vulnerabilities') {
                return (
                  <div className="suggestions-row">
                    <button className="suggestion-chip" onClick={() => sendMessage("How do I fix these?")}>
                      🔧 Generate remediation plan
                    </button>
                  </div>
                );
              }
              return null;
            })()}

            {/* Input Box Panel */}
            <div className="input-panel">
              <textarea
                ref={textareaRef}
                rows={1}
                placeholder="Describe assessment objective (e.g., 'scan OT network', 'assess vulnerabilities')..."
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={wsStatus !== 'connected'}
              />
              <button 
                onClick={() => sendMessage()} 
                className="input-action-btn send-btn"
                disabled={wsStatus !== 'connected' || !inputText.trim()}
              >
                <Send size={16} />
              </button>
            </div>

            <div className="input-hint">
              <span>Press Enter to send, Shift+Enter for newline</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
