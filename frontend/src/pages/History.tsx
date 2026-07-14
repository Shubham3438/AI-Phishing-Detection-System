/**
 * History Page - View past URL scans
 */

import React, { useEffect, useState } from 'react';
import { Loader, AlertCircle, Clock, ChevronLeft, ChevronRight } from 'lucide-react';
import { apiClient } from '../api';
import { ScanHistoryItem } from '../types';

export const History: React.FC = () => {
  const [history, setHistory] = useState<ScanHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<'all' | 'safe' | 'suspicious' | 'phishing'>('all');
  const [page, setPage] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [total, setTotal] = useState(0);

  const pageSize = 20;

  useEffect(() => {
    loadHistory();
  }, [page, filter]);

  const loadHistory = async () => {
    setLoading(true);
    setError(null);

    try {
      const result = await apiClient.getHistory(pageSize, page * pageSize);
      let filtered = result.items;

      if (filter !== 'all') {
        filtered = filtered.filter((item) => item.verdict === filter);
      }

      setHistory(filtered);
      setHasMore(result.has_more);
      setTotal(result.total);
    } catch (err) {
      setError((err as Error).message || 'Failed to load history');
    } finally {
      setLoading(false);
    }
  };

  const getVerdictConfig = (verdict: string) => {
    switch (verdict) {
      case 'safe':
        return { color: '#10B981', bg: 'bg-emerald-500/20', text: 'text-emerald-300', label: 'Safe' };
      case 'suspicious':
        return { color: '#F59E0B', bg: 'bg-amber-500/20', text: 'text-amber-300', label: 'Suspicious' };
      case 'phishing':
        return { color: '#EF4444', bg: 'bg-red-500/20', text: 'text-red-300', label: 'Phishing' };
      default:
        return { color: '#06B6D4', bg: 'bg-cyan-500/20', text: 'text-cyan-300', label: 'Unknown' };
    }
  };

  const getRiskScoreColor = (score: number) => {
    if (score < 30) return '#10B981';
    if (score < 70) return '#F59E0B';
    return '#EF4444';
  };

  return (
    <div className="min-h-screen pt-12 pb-20 px-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-10 animate-fadeIn">
          <h1 className="text-5xl font-black text-transparent bg-gradient-to-r from-cyan-400 via-purple-500 to-pink-500 bg-clip-text mb-3">
            Scan History
          </h1>
          <p className="text-gray-400 text-lg">View all previously scanned URLs and their risk assessments</p>
        </div>

        {/* Filters */}
        <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6 mb-6">
          <div className="flex flex-col md:flex-row gap-6 items-center justify-between">
            <div className="flex gap-2 flex-wrap">
              {(['all', 'safe', 'suspicious', 'phishing'] as const).map((verdict) => (
                <button
                  key={verdict}
                  onClick={() => {
                    setFilter(verdict);
                    setPage(0);
                  }}
                  className={`px-4 py-2 rounded-xl font-bold transition-all ${
                    filter === verdict
                      ? 'bg-gradient-to-r from-cyan-500 to-purple-600 text-white shadow-lg shadow-purple-500/50'
                      : 'bg-white/10 text-gray-300 hover:bg-white/20'
                  }`}
                >
                  {verdict === 'all' ? 'All' : verdict.charAt(0).toUpperCase() + verdict.slice(1)}
                </button>
              ))}
            </div>
            <div className="bg-gradient-to-r from-cyan-500/20 to-purple-500/20 border border-purple-500/50 rounded-xl px-4 py-2 text-center">
              <p className="text-sm text-gray-300">
                Total scans: <span className="font-bold text-cyan-400 text-lg">{total}</span>
              </p>
            </div>
          </div>
        </div>

        {/* Error message */}
        {error && (
          <div className="bg-red-500/20 border border-red-500/50 backdrop-blur rounded-xl p-4 mb-6 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-300">{error}</p>
          </div>
        )}

        {/* Loading state */}
        {loading ? (
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/20 rounded-2xl p-16 text-center">
            <Loader className="w-12 h-12 text-cyan-400 animate-spin mx-auto mb-4" />
            <p className="text-gray-300 font-semibold">Loading history...</p>
          </div>
        ) : history.length === 0 ? (
          <div className="bg-slate-800/50 backdrop-blur border border-purple-500/20 rounded-2xl p-16 text-center">
            <Clock className="w-12 h-12 text-cyan-400/50 mx-auto mb-4" />
            <p className="text-gray-300 text-lg font-semibold">No scan history found</p>
            <p className="text-gray-400 text-sm mt-2">Start scanning URLs to build your history</p>
          </div>
        ) : (
          <>
            {/* History Cards */}
            <div className="grid grid-cols-1 gap-4 mb-6">
              {history.map((item, idx) => {
                const verdict = getVerdictConfig(item.verdict);
                return (
                  <div
                    key={idx}
                    className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6 hover:border-purple-500/50 transition-all group"
                  >
                    <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                      {/* URL */}
                      <div className="flex-1 min-w-0">
                        <p className="text-xs text-gray-400 font-semibold mb-2">URL</p>
                        <p className="text-sm text-gray-200 font-mono break-all hover:text-cyan-300 transition-colors">
                          {item.url}
                        </p>
                      </div>

                      {/* Risk Score */}
                      <div className="flex md:flex-col items-center md:items-end gap-4 md:gap-2">
                        <div>
                          <p className="text-xs text-gray-400 font-semibold">Risk Score</p>
                          <p className="text-3xl font-black" style={{ color: getRiskScoreColor(item.risk_score) }}>
                            {item.risk_score}
                          </p>
                        </div>

                        {/* Verdict Badge */}
                        <div className={`${verdict.bg} border border-transparent rounded-xl px-3 py-1 flex-shrink-0`}>
                          <span className={`text-xs font-bold ${verdict.text}`}>
                            {verdict.label.toUpperCase()}
                          </span>
                        </div>
                      </div>

                      {/* Date */}
                      <div className="text-right">
                        <p className="text-xs text-gray-400 font-semibold">Scanned At</p>
                        <p className="text-sm text-gray-300">
                          {new Date(item.scanned_at).toLocaleString()}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Pagination */}
            <div className="flex justify-between items-center">
              <button
                onClick={() => setPage(page - 1)}
                disabled={page === 0}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 disabled:from-slate-700 disabled:to-slate-700 text-white rounded-xl font-bold transition-all disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-4 h-4" />
                Previous
              </button>
              <p className="text-gray-300 font-semibold">
                Page <span className="text-cyan-400">{page + 1}</span>
              </p>
              <button
                onClick={() => setPage(page + 1)}
                disabled={!hasMore}
                className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 disabled:from-slate-700 disabled:to-slate-700 text-white rounded-xl font-bold transition-all disabled:cursor-not-allowed"
              >
                Next
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};
