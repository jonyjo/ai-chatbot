// Load saved settings
chrome.storage.sync.get(["apiUrl", "widgetPosition", "widgetTheme", "widgetTitle", "widgetColor"], (result) => {
    if (result.apiUrl) document.getElementById("apiUrl").value = result.apiUrl;
    if (result.widgetTitle) document.getElementById("widgetTitle").value = result.widgetTitle;
    if (result.widgetColor) document.getElementById("widgetColor").value = result.widgetColor;

    const position = result.widgetPosition || "right";
    const theme = result.widgetTheme || "dark";

    document.querySelectorAll("[data-position]").forEach(btn => {
        if (btn.dataset.position === position) btn.classList.add("active");
    });

    document.querySelectorAll("[data-theme]").forEach(btn => {
        if (btn.dataset.theme === theme) btn.classList.add("active");
    });
});

// Toggle handlers
document.querySelectorAll("[data-position]").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll("[data-position]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
    });
});

document.querySelectorAll("[data-theme]").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll("[data-theme]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
    });
});

// Save settings
document.getElementById("saveBtn").addEventListener("click", () => {
    const apiUrl = document.getElementById("apiUrl").value;
    const widgetTitle = document.getElementById("widgetTitle").value;
    const widgetColor = document.getElementById("widgetColor").value;
    const position = document.querySelector("[data-position].active")?.dataset.position || "right";
    const theme = document.querySelector("[data-theme].active")?.dataset.theme || "dark";

    chrome.storage.sync.set({ apiUrl, widgetPosition: position, widgetTheme: theme, widgetTitle, widgetColor }, () => {
        const status = document.getElementById("status");
        status.replaceChildren();
        const dot1 = document.createElement("span");
        dot1.className = "status-dot";
        const text1 = document.createElement("span");
        text1.textContent = "Saved!";
        status.appendChild(dot1);
        status.appendChild(text1);

        setTimeout(() => {
            status.replaceChildren();
            const dot2 = document.createElement("span");
            dot2.className = "status-dot";
            const text2 = document.createElement("span");
            text2.textContent = "Ready";
            status.appendChild(dot2);
            status.appendChild(text2);
        }, 2000);

        sendToContentScript({ type: "UPDATE_SETTINGS", apiUrl, position, theme, title: widgetTitle, color: widgetColor });
    });
});

document.getElementById("toggleWidgetBtn").addEventListener("click", () => {
    sendToContentScript({ type: "TOGGLE_WIDGET" });
    window.close();
});

document.getElementById("askAboutPageBtn").addEventListener("click", () => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        sendToContentScript({ type: "ASK_ABOUT_PAGE", url: tabs[0]?.url || "" });
        window.close();
    });
});

function sendToContentScript(message) {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        if (!tabs || tabs.length === 0) return;
        chrome.tabs.sendMessage(tabs[0].id, message).catch(() => {
            console.log("Content script not ready");
        });
    });
}