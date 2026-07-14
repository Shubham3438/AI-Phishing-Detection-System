const API_URL = "http://localhost:8000/api/scan";

// Listen for URL navigations before the page fully loads
chrome.webNavigation.onBeforeNavigate.addListener(async (details) => {
    if (details.frameId === 0) { // Only scan the main browser frame, ignore iframes
        const targetUrl = details.url;
        
        // Ignore safe browser internal pages
        if (targetUrl.startsWith("chrome://") || targetUrl.startsWith("edge://")) return;

        try {
            const response = await fetch(API_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ url: targetUrl })
            });
            
            if (response.ok) {
                const data = await response.json();

                // --- MOCKING HIGH RISK SCORE FOR TESTING ---
                if (targetUrl.includes("example.com")) {
                    data.risk_score = 99.9;
                    data.xai_top_phishing_factors = [
                        { feature: "suspicious_tld", contribution: 0.45 },
                        { feature: "num_at_symbols", contribution: 0.32 },
                        { feature: "domain_age_days", contribution: 0.15 }
                    ];
                }
                // -------------------------------------------

                // If ML determines risk score > 75%, inject the warning overlay
                if (data.risk_score > 75) {
                    chrome.scripting.executeScript({
                        target: { tabId: details.tabId },
                        files: ["content.js"]
                    }, () => {
                        chrome.tabs.sendMessage(details.tabId, { action: "show_warning", data: data });
                    });
                }
            }
        } catch (err) { console.error("Phishing AI Unreachable:", err); }
    }
});