/**
 * Phishing Shield - Content Script
 * Injects context menu and handles page interactions
 */

// Add context menu on right-click
document.addEventListener('contextmenu', (e) => {
  const url = e.target.href || e.target.src;
  if (url && (url.startsWith('http://') || url.startsWith('https://'))) {
    // Badge already handles this, just for future expansion
  }
}, true);

// Log page load
console.log('[Phishing Shield] Content script loaded');
