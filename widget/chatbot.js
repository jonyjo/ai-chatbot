/**
 * AI Chatbot — Modern Embeddable Widget
 * Beautiful UI with glass morphism effects
 */
(function () {
  "use strict";

  const existing = document.getElementById("ai-chatbot-widget");
  if (existing) existing.remove();

  const scriptTag = document.currentScript || document.querySelector("script[src*='chatbot.js']");
  const config = {
    apiUrl: (scriptTag?.getAttribute("data-api-url") || "http://localhost:8002").replace(/\/$/, ""),
    title: scriptTag?.getAttribute("data-title") || "AI Assistant",
    theme: scriptTag?.getAttribute("data-theme") || "dark",
    position: scriptTag?.getAttribute("data-position") || "right",
    primaryColor: scriptTag?.getAttribute("data-primary-color") || "#6C5CE7",
    sessionId: scriptTag?.getAttribute("data-session-id") || _getOrGenerateSessionId(),
    pageUrl: scriptTag?.getAttribute("data-page-url") || "",
  };

  const isDark = config.theme === "dark";

  // Modern styles with glass morphism
  const styles = `
    :host {
      --primary: ${config.primaryColor};
      --primary-glow: ${config.primaryColor}20;
      --primary-dark: ${_adjustBrightness(config.primaryColor, -20)};
      --bg-primary: ${isDark ? "#0f0f1a" : "#ffffff"};
      --bg-secondary: ${isDark ? "#1a1a2e" : "#f8f9fa"};
      --bg-glass: ${isDark ? "rgba(26, 26, 46, 0.8)" : "rgba(255, 255, 255, 0.8)"};
      --text-primary: ${isDark ? "#f1f2f6" : "#1a1a2e"};
      --text-secondary: ${isDark ? "#8b8ea8" : "#6c757d"};
      --border: ${isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.1)"};
      --shadow-sm: 0 2px 8px rgba(0,0,0,0.1);
      --shadow-lg: 0 20px 60px rgba(0,0,0,0.3);
      --shadow-glow: 0 0 20px ${config.primaryColor}40;
      --radius-sm: 12px;
      --radius-md: 16px;
      --radius-lg: 24px;
      --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      
      all: initial;
      font-family: var(--font);
      position: fixed;
      bottom: 24px;
      ${config.position === "left" ? "left: 24px" : "right: 24px"};
      z-index: 99999;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    /* Floating Action Button */
    .fab {
      width: 56px;
      height: 56px;
      border-radius: 28px;
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      color: white;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      box-shadow: var(--shadow-lg), var(--shadow-glow);
      transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
      font-size: 24px;
      backdrop-filter: blur(10px);
      position: relative;
    }
    
    .fab:hover {
      transform: scale(1.1);
      box-shadow: 0 25px 50px rgba(0,0,0,0.4), 0 0 30px ${config.primaryColor}80;
    }
    
    .fab.open {
      transform: scale(0) rotate(180deg);
      opacity: 0;
      pointer-events: none;
    }
    
    .fab::before {
      content: '';
      position: absolute;
      inset: -2px;
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      border-radius: 28px;
      z-index: -1;
      opacity: 0.5;
      filter: blur(8px);
    }

    /* Chat Window */
    .chat-window {
      position: absolute;
      bottom: 80px;
      ${config.position === "left" ? "left: 0" : "right: 0"};
      width: 400px;
      height: 600px;
      background: var(--bg-glass);
      backdrop-filter: blur(20px);
      border-radius: var(--radius-lg);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      opacity: 0;
      transform: translateY(20px) scale(0.95);
      pointer-events: none;
      transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    
    .chat-window.open {
      opacity: 1;
      transform: translateY(0) scale(1);
      pointer-events: all;
    }

    /* Header */
    .header {
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      padding: 20px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: relative;
      overflow: hidden;
    }
    
    .header::before {
      content: '';
      position: absolute;
      top: -50%;
      right: -50%;
      width: 200%;
      height: 200%;
      background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
      pointer-events: none;
    }
    
    .header-title {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    
    .avatar {
      width: 36px;
      height: 36px;
      background: rgba(255,255,255,0.2);
      border-radius: 18px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      backdrop-filter: blur(5px);
    }
    
    .title-text {
      font-size: 18px;
      font-weight: 600;
      color: white;
      letter-spacing: -0.3px;
    }
    
    .status-badge {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 11px;
      color: rgba(255,255,255,0.8);
    }
    
    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 4px;
      background: #4ade80;
      box-shadow: 0 0 8px #4ade80;
      animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.6; transform: scale(1.1); }
    }
    
    .close-btn {
      width: 32px;
      height: 32px;
      border-radius: 16px;
      background: rgba(255,255,255,0.2);
      border: none;
      color: white;
      font-size: 18px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.2s;
      backdrop-filter: blur(5px);
    }
    
    .close-btn:hover {
      background: rgba(255,255,255,0.3);
      transform: scale(1.1);
    }

    /* Messages Container */
    .messages-container {
      flex: 1;
      overflow-y: auto;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      scrollbar-width: thin;
    }
    
    .messages-container::-webkit-scrollbar {
      width: 4px;
    }
    
    .messages-container::-webkit-scrollbar-track {
      background: var(--border);
      border-radius: 2px;
    }
    
    .messages-container::-webkit-scrollbar-thumb {
      background: var(--primary);
      border-radius: 2px;
    }

    /* Message Bubbles */
    .message {
      max-width: 85%;
      animation: slideIn 0.3s ease;
    }
    
    @keyframes slideIn {
      from {
        opacity: 0;
        transform: translateY(10px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }
    
    .message.user {
      align-self: flex-end;
    }
    
    .message.bot {
      align-self: flex-start;
    }
    
    .bubble {
      padding: 12px 16px;
      border-radius: 18px;
      font-size: 14px;
      line-height: 1.5;
      word-wrap: break-word;
    }
    
    .message.user .bubble {
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      color: white;
      border-bottom-right-radius: 4px;
      box-shadow: var(--shadow-sm);
    }
    
    .message.bot .bubble {
      background: var(--bg-secondary);
      color: var(--text-primary);
      border-bottom-left-radius: 4px;
      box-shadow: var(--shadow-sm);
    }
    
    .timestamp {
      font-size: 10px;
      color: var(--text-secondary);
      margin-top: 4px;
      margin-left: 8px;
    }
    
    .message.user .timestamp {
      text-align: right;
    }

    /* Typing Indicator */
    .typing-indicator {
      display: none;
      align-self: flex-start;
      padding: 12px 16px;
      background: var(--bg-secondary);
      border-radius: 18px;
      border-bottom-left-radius: 4px;
      gap: 4px;
    }
    
    .typing-indicator.active {
      display: flex;
      align-items: center;
    }
    
    .typing-dot {
      width: 6px;
      height: 6px;
      border-radius: 3px;
      background: var(--primary);
      animation: typing 1.4s infinite;
    }
    
    .typing-dot:nth-child(2) { animation-delay: 0.2s; }
    .typing-dot:nth-child(3) { animation-delay: 0.4s; }
    
    @keyframes typing {
      0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
      30% { transform: translateY(-8px); opacity: 1; }
    }

    /* Loading State for Bot Messages */
    .message.bot.loading .bubble {
      padding: 12px 20px;
      min-width: 60px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    
    .loading-dots {
      display: inline-flex;
      gap: 4px;
      align-items: center;
    }
    
    .loading-dot {
      width: 6px;
      height: 6px;
      border-radius: 3px;
      background: var(--text-secondary);
      animation: bounce 1.4s infinite;
    }
    
    .loading-dot:nth-child(2) { animation-delay: 0.2s; }
    .loading-dot:nth-child(3) { animation-delay: 0.4s; }
    
    @keyframes bounce {
      0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
      40% { transform: scale(1); opacity: 1; }
    }

    /* Input Area */
    .input-area {
      padding: 16px 20px;
      border-top: 1px solid var(--border);
      background: var(--bg-glass);
      backdrop-filter: blur(10px);
      display: flex;
      gap: 12px;
      align-items: flex-end;
    }
    
    .input-field {
      flex: 1;
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 10px 16px;
      font-size: 14px;
      font-family: var(--font);
      color: var(--text-primary);
      resize: none;
      max-height: 100px;
      min-height: 40px;
      line-height: 1.4;
      transition: all 0.2s;
    }
    
    .input-field:focus {
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 3px var(--primary-glow);
    }
    
    .input-field::placeholder {
      color: var(--text-secondary);
    }
    
    .send-button {
      width: 40px;
      height: 40px;
      border-radius: 20px;
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      border: none;
      color: white;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.2s;
      flex-shrink: 0;
    }
    
    .send-button:hover:not(:disabled) {
      transform: scale(1.05);
      box-shadow: var(--shadow-glow);
    }
    
    .send-button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    
    .send-icon {
      width: 18px;
      height: 18px;
    }

    /* Welcome Message */
    .welcome-message {
      text-align: center;
      padding: 40px 20px;
    }
    
    .welcome-icon {
      font-size: 48px;
      margin-bottom: 16px;
    }
    
    .welcome-text {
      font-size: 14px;
      color: var(--text-secondary);
      line-height: 1.6;
    }
    
    .welcome-title {
      font-size: 18px;
      font-weight: 600;
      color: var(--text-primary);
      margin-bottom: 8px;
    }

    /* Error Message */
    .error-message {
      background: rgba(239, 68, 68, 0.1);
      border: 1px solid rgba(239, 68, 68, 0.3);
      color: #ef4444;
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 12px;
      text-align: center;
      margin: 10px;
    }

    /* Page Context Banner */
    .context-banner {
      background: linear-gradient(135deg, ${config.primaryColor}15, ${config.primaryColor}08);
      border-left: 3px solid var(--primary);
      padding: 10px 12px;
      margin: 8px 16px;
      border-radius: 12px;
      font-size: 11px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    
    .context-icon {
      font-size: 14px;
    }
    
    .context-text {
      flex: 1;
      color: var(--text-secondary);
      line-height: 1.4;
    }
    
    .context-link {
      color: var(--primary);
      text-decoration: none;
      font-size: 11px;
    }

    /* Responsive */
    @media (max-width: 480px) {
      .chat-window {
        width: calc(100vw - 32px);
        height: calc(100vh - 100px);
        bottom: 72px;
        ${config.position === "left" ? "left: 0" : "right: 0"};
      }
      
      .fab {
        bottom: 16px;
        ${config.position === "left" ? "left: 16px" : "right: 16px"};
      }
    }
  `;

  // Helper to create SVG icon
  function createSendIcon() {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2");
    svg.classList.add("send-icon");

    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", "22");
    line.setAttribute("y1", "2");
    line.setAttribute("x2", "11");
    line.setAttribute("y2", "13");
    svg.appendChild(line);

    const polygon = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
    polygon.setAttribute("points", "22 2 15 22 11 13 2 9 22 2");
    svg.appendChild(polygon);

    return svg;
  }

  function createLoadingDots() {
    const container = document.createElement("div");
    container.className = "loading-dots";
    for (let i = 0; i < 3; i++) {
      const dot = document.createElement("span");
      dot.className = "loading-dot";
      container.appendChild(dot);
    }
    return container;
  }

  // Build DOM
  const host = document.createElement("div");
  host.id = "ai-chatbot-widget";
  const shadow = host.attachShadow({ mode: "closed" });

  const styleEl = document.createElement("style");
  styleEl.textContent = styles;
  shadow.appendChild(styleEl);

  const container = document.createElement("div");

  // FAB Button
  const fab = document.createElement("div");
  fab.className = "fab";
  fab.setAttribute("aria-label", "Open chat");
  fab.textContent = "💬";
  container.appendChild(fab);

  // Chat Window
  const chatWindow = document.createElement("div");
  chatWindow.className = "chat-window";

  // Header
  const header = document.createElement("div");
  header.className = "header";

  const headerTitle = document.createElement("div");
  headerTitle.className = "header-title";

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = "🤖";
  headerTitle.appendChild(avatar);

  const titleDiv = document.createElement("div");
  const titleText = document.createElement("div");
  titleText.className = "title-text";
  titleText.textContent = config.title;
  titleDiv.appendChild(titleText);

  const statusDiv = document.createElement("div");
  statusDiv.className = "status-badge";
  const statusDot = document.createElement("div");
  statusDot.className = "status-dot";
  statusDiv.appendChild(statusDot);
  statusDiv.appendChild(document.createTextNode("Online"));
  titleDiv.appendChild(statusDiv);

  headerTitle.appendChild(titleDiv);

  const closeBtn = document.createElement("button");
  closeBtn.className = "close-btn";
  closeBtn.textContent = "✕";

  header.appendChild(headerTitle);
  header.appendChild(closeBtn);
  chatWindow.appendChild(header);

  // Messages Container
  const messagesContainer = document.createElement("div");
  messagesContainer.className = "messages-container";

  // Welcome Message
  const welcomeMsg = document.createElement("div");
  welcomeMsg.className = "welcome-message";
  welcomeMsg.setAttribute("role", "complementary");
  welcomeMsg.setAttribute("aria-label", "Chat welcome message");

  const welcomeIcon = document.createElement('div');
  welcomeIcon.className = 'welcome-icon';
  welcomeIcon.textContent = '🤖';
  welcomeMsg.appendChild(welcomeIcon);

  const welcomeTitle = document.createElement('div');
  welcomeTitle.className = 'welcome-title';
  welcomeTitle.textContent = `Hello! I'm ${config.title}`;
  welcomeMsg.appendChild(welcomeTitle);

  const welcomeText = document.createElement('div');
  welcomeText.className = 'welcome-text';
  welcomeText.textContent = 'I can help you understand this page and answer your questions. What would you like to know?';
  welcomeMsg.appendChild(welcomeText);

  // Quick Actions
  const quickActions = document.createElement("div");
  quickActions.className = "quick-actions";
  quickActions.innerHTML = `
    <button class="quick-action-btn" data-action="analyze">
      <span class="action-icon">📊</span>
      <span class="action-text">Analyze Page</span>
    </button>
    <button class="quick-action-btn" data-action="faq">
      <span class="action-icon">❓</span>
      <span class="action-text">Ask FAQ</span>
    </button>
    <button class="quick-action-btn" data-action="search">
      <span class="action-icon">🔍</span>
      <span class="action-text">Search Content</span>
    </button>
  `;

  // Typing Indicator
  const typingIndicator = document.createElement("div");
  typingIndicator.className = "typing-indicator";
  typingIndicator.setAttribute("role", "status");
  typingIndicator.setAttribute("aria-label", "AI is typing");
  for (let i = 0; i < 3; i++) {
    const dot = document.createElement("div");
    dot.className = "typing-dot";
    typingIndicator.appendChild(dot);
  }

  chatWindow.appendChild(messagesContainer);
  messagesContainer.appendChild(typingIndicator);
  messagesContainer.appendChild(welcomeMsg);

  // Input Area
  const inputArea = document.createElement("div");
  inputArea.className = "input-area";

  const input = document.createElement("textarea");
  input.className = "input-field";
  input.placeholder = "Type your message...";
  input.rows = 1;

  const sendBtn = document.createElement("button");
  sendBtn.className = "send-button";
  sendBtn.appendChild(createSendIcon());

  inputArea.appendChild(input);
  inputArea.appendChild(sendBtn);
  chatWindow.appendChild(inputArea);

  container.appendChild(chatWindow);
  shadow.appendChild(container);
  document.body.appendChild(host);

  // Extension context detection
  const isExtensionContext = typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.id;
  const pageTitle = config.pageUrl ? (window.__currentPageData?.title || scriptTag?.getAttribute("data-page-title") || "") : "";

  if (config.pageUrl) {
    const contextBanner = document.createElement("div");
    contextBanner.className = "context-banner";
    contextBanner.innerText = '';

    const contextIcon = document.createElement('span');
    contextIcon.className = 'context-icon';
    contextIcon.textContent = '🌐';
    contextBanner.appendChild(contextIcon);

    const contextText = document.createElement('span');
    contextText.className = 'context-text';
    contextText.textContent = `Ready: ${(pageTitle || config.pageUrl).substring(0, 50)}`;
    contextBanner.appendChild(contextText);

    messagesContainer.insertBefore(contextBanner, welcomeMsg);
  }

  // Event handlers
  let isOpen = false;
  let isStreaming = false;

  function toggleChat() {
    isOpen = !isOpen;
    fab.classList.toggle("open", isOpen);
    chatWindow.classList.toggle("open", isOpen);
    if (isOpen) setTimeout(() => input.focus(), 300);
  }

  fab.addEventListener("click", toggleChat);
  closeBtn.addEventListener("click", toggleChat);

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 100) + "px";
  });

  function addMessage(text, type) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${type}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    msgDiv.appendChild(bubble);

    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const timestamp = document.createElement("div");
    timestamp.className = "timestamp";
    timestamp.textContent = time;
    msgDiv.appendChild(timestamp);

    messagesContainer.insertBefore(msgDiv, typingIndicator);
    scrollToBottom();
    return msgDiv;
  }

  function scrollToBottom() {
    requestAnimationFrame(() => {
      messagesContainer.scrollTop = messagesContainer.scrollHeight;
    });
  }

  async function sendMessage() {
    const text = input.value.trim();
    if (!text || isStreaming) return;

    const welcome = messagesContainer.querySelector(".welcome-message");
    if (welcome) welcome.remove();

    addMessage(text, "user");
    input.value = "";
    input.style.height = "auto";

    isStreaming = true;
    sendBtn.disabled = true;
    typingIndicator.classList.add("active");
    scrollToBottom();

    let botMsgDiv = null;

    try {
      const res = await fetch(`${config.apiUrl}/chat-stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: config.sessionId,
          message: text,
          page_url: config.pageUrl || undefined,
        }),
      });

      if (!res.ok) throw new Error(`Server error: ${res.status}`);

      typingIndicator.classList.remove("active");

      botMsgDiv = document.createElement("div");
      botMsgDiv.className = "message bot loading";
      const bubble = document.createElement("div");
      bubble.className = "bubble";
      bubble.appendChild(createLoadingDots());
      botMsgDiv.appendChild(bubble);
      messagesContainer.insertBefore(botMsgDiv, typingIndicator);
      scrollToBottom();

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let fullResponse = "";
      let isFirstChunk = true;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        if (chunk) {
          if (isFirstChunk) {
            botMsgDiv.classList.remove("loading");
            while (bubble.firstChild) bubble.removeChild(bubble.firstChild);
            isFirstChunk = false;
          }
          fullResponse += chunk;
          bubble.textContent = fullResponse;
          scrollToBottom();
        }
      }

      const timestamp = document.createElement("div");
      timestamp.className = "timestamp";
      timestamp.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      botMsgDiv.appendChild(timestamp);

    } catch (err) {
      typingIndicator.classList.remove("active");
      if (botMsgDiv) botMsgDiv.remove();

      const errorDiv = document.createElement("div");
      errorDiv.className = "error-message";
      errorDiv.textContent = "Failed to connect. Please make sure the backend is running.";
      messagesContainer.insertBefore(errorDiv, typingIndicator);
      scrollToBottom();
      console.error("[AI Chatbot]", err);
    } finally {
      isStreaming = false;
      sendBtn.disabled = false;
      input.focus();
    }
  }

  sendBtn.addEventListener("click", sendMessage);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  loadSessionHistory();

  async function loadSessionHistory() {
    try {
      const res = await fetch(`${config.apiUrl}/sessions/${config.sessionId}`);
      if (res.ok) {
        const data = await res.json();
        if (data.messages && data.messages.length > 0) {
          const welcome = messagesContainer.querySelector(".welcome-message");
          if (welcome) welcome.remove();

          data.messages.forEach(msg => {
            addMessage(msg.content, msg.role === "user" ? "user" : "bot");
          });
        }
      }
    } catch (err) {
      console.warn("[AI Chatbot] Could not fetch history:", err);
    }
  }

  function _getOrGenerateSessionId() {
    let sid = sessionStorage.getItem("ai_chatbot_session_id");
    if (!sid) {
      sid = "s_" + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
      sessionStorage.setItem("ai_chatbot_session_id", sid);
    }
    return sid;
  }

  function _adjustBrightness(hex, percent) {
    const num = parseInt(hex.replace("#", ""), 16);
    const r = Math.min(255, Math.max(0, (num >> 16) + percent));
    const g = Math.min(255, Math.max(0, ((num >> 8) & 0x00ff) + percent));
    const b = Math.min(255, Math.max(0, (num & 0x0000ff) + percent));
    return "#" + (0x1000000 + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }
})();
