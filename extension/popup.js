/**
 * Phishing Shield - Chrome Extension Popup Script
 */

const API_URL = 'http://localhost:8000';
const DASHBOARD_URL = 'http://localhost:3000';

// DOM elements
const elements = {
  loading: document.getElementById('loading'),
  error: document.getElementById('error'),
  result: document.getElementById('result'),
  noUrl: document.getElementById('noUrl'),
  urlDisplay: document.getElementById('url-display'),
  scoreNumber: document.getElementById('scoreNumber'),
  verdictBadge: document.getElementById('verdictBadge'),
  confidence: document.getElementById('confidence'),
  featuresList: document.getElementById('featuresList'),
  riskBar: document.getElementById('riskBar'),
  technicalDetails: document.getElementById('technicalDetails'),
  retryBtn: document.getElementById('retryBtn'),
  dashboardBtn: document.getElementById('dashboardBtn'),
  dashboardBtn2: document.getElementById('dashboardBtn2'),
  reportBtn: document.getElementById('reportBtn')
};

// Initialize
document.addEventListener('DOMContentLoaded', init);

async function init() {
  try {
    // Get current tab
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    if (!tab.url || !isValidURL(tab.url)) {
      showState('noUrl');
      return;
    }

    // Try to get cached result first
    const cached = await getCachedResult(tab.id);
    if (cached) {
      displayResult(cached, tab.url);
    } else {
      // Show loading
      showState('loading');

      // Try to get latest result or scan
      try {
        const result = await scanURL(tab.url);
        displayResult(result, tab.url);
      } catch (error) {
        console.error('Scan error:', error);
        showState('error');
      }
    }
  } catch (error) {
    console.error('Init error:', error);
    showState('error');
  }
}

/**
 * Check if URL is valid to scan
 */
function isValidURL(url) {
  const invalidPatterns = [
    /^chrome:\/\//,
    /^edge:\/\//,
    /^about:/,
    /^moz-extension:\/\//,
    /^chrome-extension:\/\//,
    /^file:\/\//
  ];

  return !invalidPatterns.some(pattern => pattern.test(url));
}

/**
 * Get cached scan result from storage
 */
async function getCachedResult(tabId) {
  return new Promise((resolve) => {
    chrome.storage.local.get([`scan_${tabId}`], (result) => {
      resolve(result[`scan_${tabId}`] || null);
    });
  });
}

/**
 * Scan URL via API
 */
async function scanURL(url) {
  const response = await fetch(`${API_URL}/api/scan`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ url })
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }

  return response.json();
}

/**
 * Display scan result
 */
function displayResult(result, url) {
  showState('result');

  // URL
  elements.urlDisplay.textContent = truncateURL(url, 40);
  elements.urlDisplay.title = url;

  // Score
  elements.scoreNumber.textContent = result.risk_score;
  elements.scoreNumber.className = `score-number ${result.verdict}`;

  // Verdict badge
  elements.verdictBadge.textContent = result.verdict.toUpperCase();
  elements.verdictBadge.className = `verdict-badge ${result.verdict}`;

  // Risk bar
  updateRiskBar(result.risk_score);

  // Confidence
  elements.confidence.textContent = `${(result.confidence * 100).toFixed(1)}%`;

  // Features
  displayFeatures(result.top_features);

  // Technical details
  displayTechnicalDetails(result);
}

/**
 * Update risk bar based on score
 */
function updateRiskBar(score) {
  const percentage = Math.min(Math.max(score, 0), 100);
  elements.riskBar.style.width = `${percentage}%`;

  if (score < 30) {
    elements.riskBar.className = 'risk-bar safe';
  } else if (score < 70) {
    elements.riskBar.className = 'risk-bar suspicious';
  } else {
    elements.riskBar.className = 'risk-bar phishing';
  }
}

/**
 * Display top risk features
 */
function displayFeatures(features) {
  if (!features || features.length === 0) {
    elements.featuresList.innerHTML = '<p class="no-features">No feature data</p>';
    return;
  }

  const html = features.slice(0, 3).map(f => `
    <div class="feature-item">
      <div class="feature-name">${formatFeatureName(f.feature)}</div>
      <div class="feature-impact">
        <span class="impact-badge ${f.direction}">${(f.impact * 100).toFixed(0)}%</span>
      </div>
    </div>
  `).join('');

  elements.featuresList.innerHTML = html;
}

/**
 * Display technical details
 */
function displayTechnicalDetails(result) {
  const html = `
    <div class="detail-row">
      <span class="label">Scan ID:</span>
      <span class="value font-mono" title="${result.scan_id}">${result.scan_id.substring(0, 12)}...</span>
    </div>
    <div class="detail-row">
      <span class="label">Risk Score:</span>
      <span class="value">${result.risk_score}/100</span>
    </div>
    <div class="detail-row">
      <span class="label">Verdict:</span>
      <span class="value">${result.verdict.toUpperCase()}</span>
    </div>
    <div class="detail-row">
      <span class="label">Confidence:</span>
      <span class="value">${(result.confidence * 100).toFixed(1)}%</span>
    </div>
    <div class="detail-row">
      <span class="label">Scanned:</span>
      <span class="value">${new Date(result.scanned_at).toLocaleString()}</span>
    </div>
  `;

  elements.technicalDetails.innerHTML = html;
}

/**
 * Format feature name
 */
function formatFeatureName(name) {
  return name
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (l) => l.toUpperCase());
}

/**
 * Truncate URL for display
 */
function truncateURL(url, maxLength) {
  if (url.length <= maxLength) return url;
  return url.substring(0, maxLength - 3) + '...';
}

/**
 * Show specific state
 */
function showState(state) {
  elements.loading.classList.add('hidden');
  elements.error.classList.add('hidden');
  elements.result.classList.add('hidden');
  elements.noUrl.classList.add('hidden');

  if (state === 'loading') {
    elements.loading.classList.remove('hidden');
  } else if (state === 'error') {
    elements.error.classList.remove('hidden');
  } else if (state === 'result') {
    elements.result.classList.remove('hidden');
  } else if (state === 'noUrl') {
    elements.noUrl.classList.remove('hidden');
  }
}

// Event listeners
elements.retryBtn?.addEventListener('click', init);
elements.dashboardBtn?.addEventListener('click', () => {
  chrome.tabs.create({ url: DASHBOARD_URL });
});
elements.dashboardBtn2?.addEventListener('click', () => {
  chrome.tabs.create({ url: DASHBOARD_URL });
});
elements.reportBtn?.addEventListener('click', () => {
  // Could open a report page or form
  chrome.tabs.create({ url: `${DASHBOARD_URL}/report` });
});
