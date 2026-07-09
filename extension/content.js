// content.js - Enhanced to pass page content to widget and auto-index

let widgetInjected = false;
let currentApiUrl = "http://localhost:8002";
let currentPosition = "right";
let currentTheme = "dark";
let currentTitle = "AI Assistant";
let currentColor = "#6C5CE7";
let isInitialized = false;
let currentPageContent = "";

function initialize() {
    if (isInitialized) return;

    chrome.storage.sync.get(["apiUrl", "widgetPosition", "widgetTheme", "widgetTitle", "widgetColor", "sessionId"], (result) => {
        currentApiUrl = result.apiUrl || "http://localhost:8002";
        currentPosition = result.widgetPosition || "right";
        currentTheme = result.widgetTheme || "dark";
        currentTitle = result.widgetTitle || "AI Assistant";
        currentColor = result.widgetColor || "#6C5CE7";
        isInitialized = true;
        console.log("🤖 AI Chatbot Extension initialized");
        extractPageContent();
    });
}

function extractPageContent() {
    try {
        const title = document.title;
        const metaDescription = document.querySelector('meta[name="description"]')?.getAttribute('content') || "";

        // Get main content
        let mainContent = "";
        const contentSelectors = ['main', 'article', '.content', '#content', '.main-content', '[role="main"]'];

        for (const selector of contentSelectors) {
            const element = document.querySelector(selector);
            if (element) {
                mainContent = element.innerText || element.textContent || "";
                if (mainContent.length > 500) break;
            }
        }

        if (!mainContent || mainContent.length < 200) {
            const paragraphs = Array.from(document.querySelectorAll('p'));
            mainContent = paragraphs.map(p => p.innerText).join('\n').substring(0, 5000);
        }

        const headings = Array.from(document.querySelectorAll('h1, h2, h3'));
        const headingText = headings.map(h => h.innerText).join(', ');

        currentPageContent = {
            url: window.location.href,
            title: title,
            description: metaDescription,
            headings: headingText,
            content: mainContent.substring(0, 8002),
            hostname: window.location.hostname
        };

        console.log("📄 Page content extracted:", currentPageContent.title);
        autoIndexPage();

    } catch (error) {
        console.error("Error extracting page content:", error);
        currentPageContent = {
            url: window.location.href,
            title: document.title,
            content: "",
            hostname: window.location.hostname
        };
    }
}

async function autoIndexPage() {
    if (!currentPageContent || !currentPageContent.content) return;

    try {
        const result = await chrome.storage.sync.get(['sessionId']);
        let sessionId = result.sessionId;
        if (!sessionId) {
            sessionId = 'ext_' + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
            chrome.storage.sync.set({ sessionId });
        }

        const response = await fetch(`${currentApiUrl}/index-page`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                session_id: sessionId,
                url: currentPageContent.url,
                title: currentPageContent.title,
                content: currentPageContent.content,
                description: currentPageContent.description,
                headings: currentPageContent.headings
            })
        });

        if (response.ok) {
            const data = await response.json();
            console.log("✅ Page indexed:", data.chunks_indexed, "chunks");
        }
    } catch (error) {
        console.warn("⚠️ Auto-index failed (backend may be offline):", error);
    }
}

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    console.log("Message received:", request.type);

    if (request.type === "PING") {
        sendResponse({ success: true, initialized: isInitialized });
        return true;
    }

    if (request.type === "TOGGLE_WIDGET") {
        if (widgetInjected) {
            removeWidget();
        } else {
            injectWidget();
        }
        sendResponse({ success: true });
        return true;
    }

    if (request.type === "UPDATE_SETTINGS") {
        currentApiUrl = request.apiUrl;
        currentPosition = request.position;
        currentTheme = request.theme;
        currentTitle = request.title;
        currentColor = request.color;
        if (widgetInjected) {
            removeWidget();
            injectWidget();
        }
        sendResponse({ success: true });
        return true;
    }

    if (request.type === "ASK_ABOUT_PAGE") {
        // Wait for widget to be ready
        if (!widgetInjected) {
            injectWidget();
            // Wait for widget to initialize
            setTimeout(() => askAboutCurrentPage(), 2000);
        } else {
            askAboutCurrentPage();
        }
        sendResponse({ success: true });
        return true;
    }

    if (request.type === "GET_PAGE_CONTENT") {
        sendResponse({ success: true, content: currentPageContent });
        return true;
    }

    return true;
});
// In injectWidget function, make sure the script is added properly
function injectWidget() {
    if (widgetInjected) return;
    if (document.getElementById("ai-chatbot-widget")) {
        widgetInjected = true;
        return;
    }

    console.log("Injecting widget with page context");

    chrome.storage.sync.get(["sessionId"], (result) => {
        const sessionId = result.sessionId || "ext_" + Math.random().toString(36).substring(2, 10) + Date.now().toString(36);
        if (!result.sessionId) chrome.storage.sync.set({ sessionId });

        const script = document.createElement("script");
        script.src = chrome.runtime.getURL("chatbot.js");
        script.setAttribute("data-api-url", currentApiUrl);
        script.setAttribute("data-position", currentPosition);
        script.setAttribute("data-theme", currentTheme);
        script.setAttribute("data-title", currentTitle);
        script.setAttribute("data-primary-color", currentColor);
        script.setAttribute("data-page-url", currentPageContent.url);
        script.setAttribute("data-page-title", currentPageContent.title);
        script.setAttribute("data-session-id", sessionId);

        script.onerror = (error) => {
            console.error("Failed to load widget script:", error);
        };

        document.head.appendChild(script);

        setTimeout(() => {
            if (document.getElementById("ai-chatbot-widget")) {
                widgetInjected = true;
                console.log("Widget successfully injected");
            }
        }, 1000);
    });
}

function sendPageToWidget() {
    const widgetHost = document.getElementById("ai-chatbot-widget");
    if (widgetHost && widgetHost.shadowRoot) {
        // Store page data where widget can access it
        window.__currentPageData = currentPageContent;
        console.log("Page data sent to widget");
    }
}

function removeWidget() {
    const existingWidget = document.getElementById("ai-chatbot-widget");
    if (existingWidget) existingWidget.remove();
    const scripts = document.querySelectorAll('script[src*="chatbot.js"]');
    scripts.forEach(script => script.remove());
    widgetInjected = false;
}

function askAboutCurrentPage() {
    console.log("Asking about current page");

    const question = `Analyze this webpage and tell me about it:\nURL: ${currentPageContent.url}\nTitle: ${currentPageContent.title}\nDescription: ${currentPageContent.description}\n\nKey Headings: ${currentPageContent.headings}\n\nMain Content Preview:\n${currentPageContent.content.substring(0, 3000)}\n\nBased on this information, please provide a helpful summary of what this page/site is about.`;

    if (!widgetInjected) {
        injectWidget();
        setTimeout(() => triggerQuestion(question), 1500);
    } else {
        triggerQuestion(question);
    }
}

function triggerQuestion(question) {
    const widgetHost = document.getElementById("ai-chatbot-widget");
    if (widgetHost && widgetHost.shadowRoot) {
        const input = widgetHost.shadowRoot.querySelector(".input-field");
        const sendBtn = widgetHost.shadowRoot.querySelector(".send-button");
        const fab = widgetHost.shadowRoot.querySelector(".fab");

        if (input && sendBtn) {
            input.value = question;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            sendBtn.click();
        } else if (fab) {
            fab.click();
            setTimeout(() => triggerQuestion(question), 500);
        }
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize);
} else {
    initialize();
}

let lastUrl = location.href;
new MutationObserver(() => {
    const url = location.href;
    if (url !== lastUrl) {
        lastUrl = url;
        widgetInjected = false;
        setTimeout(() => extractPageContent(), 1000);
    }
}).observe(document, { subtree: true, childList: true });