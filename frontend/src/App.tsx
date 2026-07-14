/**
 * Main App Component
 */

import React, { useState, useEffect } from 'react';
import { Shield, BarChart3, History, Menu, X, AlertTriangle } from 'lucide-react';
import { apiClient } from './api';
import { Scanner } from './pages/Scanner';
import { History as HistoryPage } from './pages/History';
import { Metrics } from './pages/Metrics';
import './index.css';

type PageType = 'scanner' | 'history' | 'metrics';

function App() {
  const [currentPage, setCurrentPage] = useState<PageType>('scanner');
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isHealthy, setIsHealthy] = useState(false);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    checkHealth();
    // Check health every 30 seconds
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const checkHealth = async () => {
    try {
      await apiClient.health();
      setIsHealthy(true);
      setHealthError(null);
    } catch (err) {
      setIsHealthy(false);
      setHealthError(
        'Backend API is not responding. Make sure the backend server is running on http://localhost:8000'
      );
    }
  };

  const navigationItems: { label: string; page: PageType; icon: React.ReactNode }[] = [
    { label: 'Scanner', page: 'scanner', icon: <Shield className="w-5 h-5" /> },
    { label: 'History', page: 'history', icon: <History className="w-5 h-5" /> },
    { label: 'Metrics', page: 'metrics', icon: <BarChart3 className="w-5 h-5" /> },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-purple-900">
      {/* Header */}
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-gradient-to-r from-slate-900/80 to-purple-900/80 border-b border-purple-500/20">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="relative">
              <Shield className="w-8 h-8 text-transparent bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text" />
            </div>
            <h1 className="text-2xl font-black text-transparent bg-gradient-to-r from-cyan-400 via-purple-500 to-pink-500 bg-clip-text">
              Phishing Shield
            </h1>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex gap-2">
            {navigationItems.map((item) => (
              <button
                key={item.page}
                onClick={() => setCurrentPage(item.page)}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl font-bold transition-all ${
                  currentPage === item.page
                    ? 'bg-gradient-to-r from-cyan-500 to-purple-600 text-white shadow-lg shadow-purple-500/50'
                    : 'text-gray-300 hover:text-white hover:bg-white/10'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </nav>

          {/* Health Status */}
          <div className="flex items-center gap-3">
            <div
              className={`flex items-center gap-2 px-3 py-1.5 rounded-full ${
                isHealthy
                  ? 'bg-emerald-500/20 text-emerald-300'
                  : 'bg-red-500/20 text-red-300'
              }`}
            >
              <div
                className={`w-2 h-2 rounded-full ${
                  isHealthy ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'
                }`}
              ></div>
              <span className="text-xs font-semibold">
                {isHealthy ? 'Connected' : 'Disconnected'}
              </span>
            </div>
            {/* Mobile Menu Button */}
            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              className="md:hidden p-2 hover:bg-white/10 rounded-lg text-gray-300 hover:text-white"
            >
              {isMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation */}
        {isMenuOpen && (
          <div className="md:hidden border-t border-purple-500/20 bg-slate-800/50 backdrop-blur">
            <nav className="flex flex-col gap-1 p-4">
              {navigationItems.map((item) => (
                <button
                  key={item.page}
                  onClick={() => {
                    setCurrentPage(item.page);
                    setIsMenuOpen(false);
                  }}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg font-bold transition-all w-full text-left ${
                    currentPage === item.page
                      ? 'bg-gradient-to-r from-cyan-500 to-purple-600 text-white'
                      : 'text-gray-300 hover:text-white hover:bg-white/10'
                  }`}
                >
                  {item.icon}
                  {item.label}
                </button>
              ))}
            </nav>
          </div>
        )}

        {/* Health Warning */}
        {healthError && (
          <div className="border-t border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 flex-shrink-0" />
            {healthError}
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1">
        {currentPage === 'scanner' && <Scanner />}
        {currentPage === 'history' && <HistoryPage />}
        {currentPage === 'metrics' && <Metrics />}
      </main>

      {/* Footer */}
      <footer className="border-t border-purple-500/20 bg-gradient-to-r from-slate-900/50 to-purple-900/50 backdrop-blur text-gray-400 py-6 mt-12">
        <div className="max-w-7xl mx-auto px-4 text-center text-sm">
          <p>
            Phishing Shield v1.0.0 | {' '}
            <a href="https://github.com" className="text-cyan-400 hover:text-cyan-300 transition-colors">
              GitHub
            </a>
            {' '} | Backend: {isHealthy ? '✓ Connected' : '✗ Disconnected'}
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
