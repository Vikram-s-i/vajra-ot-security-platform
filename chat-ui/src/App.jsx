import React, { useState, useEffect, useRef } from 'react';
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
          <Shield size={24} className="text-cyan-400" style={{ color: '#06b6d4' }} />
          <h2>VAJRA-OT</h2>
        </div>
        
        <div className="sidebar-content">
          <div className="sidebar-section">
            <h3>Assessment Suite</h3>
            <a href="#" className="sidebar-nav-item active">
              <Terminal size={18} />
              <span>Security Chat Console</span>
            </a>
            <a href="#" className="sidebar-nav-item">
              <Network size={18} />
              <span>Asset Mapping</span>
            </a>
            <a href="#" className="sidebar-nav-item">
              <Database size={18} />
              <span>Vulnerabilities</span>
            </a>
          </div>

          <div className="sidebar-section">
            <h3>Demonstration Targets</h3>
            <div style={{ padding: '0 12px', fontSize: '0.8rem', color: '#64748b', lineHeight: '1.4' }}>
              <p style={{ marginBottom: '6px' }}><strong>IP Scope:</strong> 127.0.0.1</p>
              <p style={{ marginBottom: '6px' }}><strong>Modbus TCP:</strong> Port 5020</p>
              <p style={{ marginBottom: '6px' }}><strong>Siemens S7:</strong> Port 1020</p>
              <p><strong>HTTP HMI:</strong> Port 8080</p>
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
            <h1>Phase 1: Network & Protocol Discovery</h1>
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
            <div style={{ margin: 'auto', maxWidth: '500px', textAlign: 'center', color: '#94a3b8' }}>
              <Shield size={48} style={{ color: '#3b82f6', margin: '0 auto 16px auto', opacity: 0.8 }} />
              <h2 style={{ fontFamily: 'Outfit', fontWeight: 600, color: '#f8fafc', marginBottom: '8px' }}>Vajra-OT Assistant Initialized</h2>
              <p style={{ fontSize: '0.9rem', color: '#64748b' }}>
                Passive listeners are active. Ready to perform safe active scans or compile asset diagnostics for the industrial zone.
              </p>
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
                    <span>{isUser ? 'Operator Console' : 'Vajra AI Analyst'}</span>
                    <span style={{ fontSize: '0.7rem', color: '#64748b', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Clock size={10} />
                      {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>

                  {msg.type === 'text' && (
                    <div className="bubble-text-wrapper">
                      {msg.text.split('\n').map((line, idx) => (
                        <p key={idx} style={{ marginBottom: line ? '8px' : '16px' }}>{line}</p>
                      ))}
                    </div>
                  )}

                  {msg.type === 'auth_prompt' && (
                    <div className="auth-checkpoint-card">
                      <div className="auth-checkpoint-header">
                        <AlertTriangle size={20} />
                        <h4>Active Probe Authorization Gating</h4>
                      </div>
                      <p className="auth-checkpoint-desc">{msg.text}</p>
                      <div className="auth-actions">
                        <button onClick={() => handleAuthAction(true)} className="btn btn-approve">
                          <CheckCircle size={14} />
                          Approve Active Scan
                        </button>
                        <button onClick={() => handleAuthAction(false)} className="btn btn-deny">
                          <XCircle size={14} />
                          Restrict (Passive Only)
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
                                {device.protocols.map((proto, pidx) => (
                                  <span className="protocol-badge" key={pidx}>{proto}</span>
                                ))}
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
            {messages.length === 0 && (
              <div className="suggestions-row">
                <button className="suggestion-chip" onClick={() => sendMessage("Scan my OT network")}>
                  ⚡ Scan my OT network
                </button>
                <button className="suggestion-chip" onClick={() => sendMessage("Discover devices")}>
                  🔍 Discover devices
                </button>
              </div>
            )}

            {/* Input Box Panel */}
            <div className="input-panel">
              <textarea
                ref={textareaRef}
                rows={1}
                placeholder="Ask Vajra-OT to scan, assess, or audit..."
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
