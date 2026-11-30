/**
 * ActivityWatch Bridge: Syncs extension telemetry directly into the dashboard
 * when loaded on http://127.0.0.1:5500 or http://localhost:5500
 */
(function() {
    let heartbeatTimer = null;

    function isExtensionAlive() {
        try {
            return typeof chrome !== "undefined" && Boolean(chrome.runtime && chrome.runtime.id);
        } catch {
            return false;
        }
    }

    function pushStateToPage() {
        if (!isExtensionAlive() || !chrome.storage || !chrome.storage.local) {
            if (heartbeatTimer) {
                clearInterval(heartbeatTimer);
                heartbeatTimer = null;
            }
            return;
        }

        try {
            chrome.storage.local.get([
                "currentWebsite",
                "previousWebsite",
                "currentDwellSec",
                "totalTabSwitches",
                "siteUsage",
                "timeline",
                "isWindowFocused",
                "historyByDate",
                "idleState",
                "totalIdleSec",
                "idleProgressSeconds",
                "idleTimeSeconds"
            ], res => {
                if (!isExtensionAlive() || chrome.runtime.lastError || !res) return;
                const stateStr = JSON.stringify(res);
                try {
                    window.localStorage.setItem("ACTIVITYWATCH_EXTENSION_STATE", stateStr);
                } catch (e) {}
                window.postMessage({
                    source: "ACTIVITYWATCH_EXTENSION_BRIDGE",
                    type: "SYNC_TELEMETRY",
                    payload: res
                }, "*");
            });
        } catch (err) {
            if (heartbeatTimer) {
                clearInterval(heartbeatTimer);
                heartbeatTimer = null;
            }
        }
    }

    // Push immediately on load
    pushStateToPage();

    // Listen to changes in storage and push to page in real time
    if (isExtensionAlive() && chrome.storage && chrome.storage.onChanged) {
        try {
            chrome.storage.onChanged.addListener((changes, areaName) => {
                if (isExtensionAlive() && areaName === "local") {
                    pushStateToPage();
                }
            });
        } catch {}
    }

    // 1-second interval heartbeat sync with auto-cleanup on reload
    heartbeatTimer = setInterval(pushStateToPage, 1000);

    // Also respond to ping requests from app.js
    window.addEventListener("message", ev => {
        if (ev.data && ev.data.source === "ACTIVITYWATCH_DASHBOARD_REQUEST") {
            pushStateToPage();
        }
    });
})();
