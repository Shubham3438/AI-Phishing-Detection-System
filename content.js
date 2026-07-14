chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "show_warning") {
        const data = request.data;
        const overlay = document.createElement("div");
        overlay.style.position = "fixed";
        overlay.style.top = "0";
        overlay.style.left = "0";
        overlay.style.width = "100vw";
        overlay.style.height = "100vh";
        overlay.style.backgroundColor = "rgba(220, 38, 38, 0.98)";
        overlay.style.color = "white";
        overlay.style.zIndex = "999999999";
        overlay.style.display = "flex";
        overlay.style.flexDirection = "column";
        overlay.style.justifyContent = "center";
        overlay.style.alignItems = "center";
        overlay.style.fontFamily = "system-ui, sans-serif";
        
        // Format Explainable AI (XAI) factors for the user
        let reasonsHtml = "";
        if (data.xai_top_phishing_factors && data.xai_top_phishing_factors.length > 0) {
            reasonsHtml += `<div style="background: rgba(0,0,0,0.5); padding: 20px; border-radius: 10px; margin-top: 20px; text-align: left;">
            <h3 style="margin-top:0;">🤖 AI Risk Factors:</h3><ul style="font-size: 18px;">`;
            data.xai_top_phishing_factors.forEach(f => {
                reasonsHtml += `<li><strong>${f.feature}</strong> heavily contributed to this block</li>`;
            });
            reasonsHtml += "</ul></div>";
        }

        overlay.innerHTML = `
            <h1 style="font-size: 48px; margin-bottom: 10px;">🚨 MALICIOUS WEBSITE BLOCKED</h1>
            <p style="font-size: 24px;">Our AI has determined this site is highly suspicious.</p>
            <p style="font-size: 20px; font-weight: bold; background: white; color: #dc2626; padding: 10px 20px; border-radius: 5px;">Risk Score: ${data.risk_score}%</p>
            ${reasonsHtml}
        `;
        document.body.appendChild(overlay);
    }
});