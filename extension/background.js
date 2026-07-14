const API_URL = 'http://localhost:8000';

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  // Run the analysis when the page finishes loading
  if (changeInfo.status === 'complete' && tab.url) {
    
    // Skip internal browser pages
    if (tab.url.startsWith('chrome://') || tab.url.startsWith('edge://')) return;

    try {
      const response = await fetch(`${API_URL}/api/scan`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ url: tab.url })
      });

      if (response.ok) {
        const analysisData = await response.json();

        // Save the result to local storage. 
        // We store it by tab URL (for the basic popup) and by tabId (for the advanced popup)
        chrome.storage.local.set({
          [tab.url]: analysisData,
          [`scan_${tabId}`]: analysisData
        });
      }
    } catch (error) {
      console.error('Phishing Shield Scan Error:', error);
    }
  }
});