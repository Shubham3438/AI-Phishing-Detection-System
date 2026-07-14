import React, { useState } from 'react';
import { Loader, CheckCircle, AlertTriangle, Shield, Zap } from 'lucide-react';
import { scanUrl } from '../api';
import { RiskGauge } from '../components/RiskGauge';

export const Scanner = () => {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url) return;
    setLoading(true);
    setError(null);
    try {
      const data = await scanUrl(url);
      setResult(data);
    } catch (err) {
      setError('Scan failed. Please ensure the backend server is running!');
    } finally {
      setLoading(false);
    }
  };

  const getVerdictConfig = (verdict: string) => {
    switch (verdict?.toLowerCase()) {
      case 'safe':
        return {
          color: '#10B981',
          bgColor: 'from-emerald-500/20 to-emerald-600/20',
          textColor: 'text-emerald-300',
          borderColor: 'border-emerald-500/50',
          icon: CheckCircle,
        };
      case 'suspicious':
        return {
          color: '#F59E0B',
          bgColor: 'from-amber-500/20 to-amber-600/20',
          textColor: 'text-amber-300',
          borderColor: 'border-amber-500/50',
          icon: AlertTriangle,
        };
      case 'phishing':
        return {
          color: '#EF4444',
          bgColor: 'from-red-500/20 to-red-600/20',
          textColor: 'text-red-300',
          borderColor: 'border-red-500/50',
          icon: AlertTriangle,
        };
      default:
        return {
          color: '#06B6D4',
          bgColor: 'from-cyan-500/20 to-cyan-600/20',
          textColor: 'text-cyan-300',
          borderColor: 'border-cyan-500/50',
          icon: Shield,
        };
    }
  };

  const config = result ? getVerdictConfig(result.verdict) : null;
  const Icon = config?.icon || Shield;

  return (
    <div className="min-h-screen pt-12 pb-20 px-4">
      <div className="max-w-4xl mx-auto">
        {/* Hero Section */}
        <div className="mb-12 animate-fadeIn text-center">
          <h1 className="text-6xl md:text-7xl font-black text-transparent bg-gradient-to-r from-cyan-400 via-purple-500 to-pink-500 bg-clip-text mb-4">
            URL Security Scanner
          </h1>
          <p className="text-gray-400 text-lg md:text-xl max-w-2xl mx-auto">
            Scan any URL and get instant phishing detection powered by advanced machine learning
          </p>
        </div>

        {/* Input Card */}
        <form
          onSubmit={handleScan}
          className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/30 rounded-2xl p-8 mb-10 hover:border-purple-500/50 transition-all"
        >
          <div className="flex flex-col md:flex-row gap-4">
            <input
              type="url"
              className="flex-1 px-6 py-4 bg-slate-700/50 border border-purple-500/30 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition-all"
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
            <button
              type="submit"
              disabled={loading}
              className="px-8 py-4 bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 disabled:from-slate-700 disabled:to-slate-700 text-white font-bold rounded-xl transition-all shadow-lg shadow-purple-500/50 disabled:shadow-none flex items-center justify-center gap-2 min-w-[140px]"
            >
              {loading ? (
                <>
                  <Loader className="w-5 h-5 animate-spin" />
                  <span>Scanning...</span>
                </>
              ) : (
                <>
                  <Zap className="w-5 h-5" />
                  <span>Scan</span>
                </>
              )}
            </button>
          </div>
        </form>

        {/* Error Message */}
        {error && (
          <div className="bg-red-500/20 border border-red-500/50 backdrop-blur rounded-xl p-4 mb-6 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-300">{error}</p>
          </div>
        )}

        {/* Results */}
        {result && config && (
          <>
            {/* Verdict Card */}
            <div className={`bg-gradient-to-br ${config.bgColor} backdrop-blur border ${config.borderColor} rounded-2xl p-8 mb-10 animate-slideUp`}>
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-4">
                  <div className="p-4 bg-white/10 rounded-xl">
                    <Icon className="w-8 h-8" style={{ color: config.color }} />
                  </div>
                  <div>
                    <p className="text-xs text-gray-400 font-semibold">VERDICT</p>
                    <p className={`text-4xl font-black ${config.textColor} uppercase`}>
                      {result.verdict}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-xs text-gray-400 font-semibold">CONFIDENCE</p>
                  <p className={`text-3xl font-black ${config.textColor}`}>
                    {(result.confidence * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
              <p className="text-gray-300 text-sm font-mono break-all">{result.url}</p>
            </div>

            {/* Risk Assessment Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-10">
              {/* Risk Score Card */}
              <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6">
                <p className="text-xs text-gray-400 font-semibold mb-3">RISK SCORE</p>
                <div className="flex items-end gap-4">
                  <p className="text-5xl font-black text-transparent bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text">
                    {result.risk_score}
                  </p>
                  <p className="text-sm text-gray-400 mb-2">/100</p>
                </div>
                <div className="h-2 bg-white/10 rounded-full overflow-hidden mt-4">
                  <div
                    className="h-full rounded-full transition-all duration-700 bg-gradient-to-r from-cyan-400 to-purple-500"
                    style={{ width: `${Math.min(result.risk_score, 100)}%` }}
                  ></div>
                </div>
              </div>

              {/* Features Analyzed Card */}
              <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6">
                <p className="text-xs text-gray-400 font-semibold mb-3">FEATURES ANALYZED</p>
                <p className="text-5xl font-black text-cyan-400">
                  {result.features_analyzed || 0}
                </p>
                <p className="text-sm text-gray-400 mt-2">ML model features</p>
              </div>

              {/* Verdict Status Card */}
              <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6 flex flex-col justify-center">
                <p className="text-xs text-gray-400 font-semibold mb-3">STATUS</p>
                <div
                  className="inline-flex items-center gap-2 w-fit px-4 py-2 rounded-lg font-bold"
                  style={{ backgroundColor: `${config.color}20`, color: config.color }}
                >
                  <div className="w-2 h-2 rounded-full" style={{ backgroundColor: config.color }}></div>
                  {result.verdict === 'safe' ? 'Safe to visit' : result.verdict === 'suspicious' ? 'Potentially risky' : 'Likely phishing'}
                </div>
              </div>
            </div>

            {/* Top Risk Factors */}
            {result.top_features && result.top_features.length > 0 && (
              <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-8 mb-10">
                <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
                  <Zap className="w-5 h-5 text-amber-400" />
                  Top Risk Factors (SHAP)
                </h3>
                <div className="space-y-4">
                  {result.top_features.slice(0, 5).map((feature: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between">
                      <div className="flex-1">
                        <p className="text-sm font-semibold text-gray-300 mb-2">{feature.name}</p>
                        <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-amber-400 to-pink-500 transition-all duration-500"
                            style={{ width: `${Math.min((feature.value / 100) * 100, 100)}%` }}
                          ></div>
                        </div>
                      </div>
                      <p className="text-sm font-bold text-amber-400 ml-4">{(feature.value * 100).toFixed(1)}%</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Detected Issues */}
            {result.detected_issues && result.detected_issues.length > 0 && (
              <div className="bg-gradient-to-br from-red-500/10 to-red-600/10 backdrop-blur border border-red-500/30 rounded-2xl p-8">
                <h3 className="text-xl font-bold text-red-300 mb-4 flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5" />
                  Detected Issues
                </h3>
                <div className="space-y-2">
                  {result.detected_issues.map((issue: string, idx: number) => (
                    <div key={idx} className="flex items-start gap-2">
                      <div className="w-1.5 h-1.5 rounded-full bg-red-400 mt-2 flex-shrink-0"></div>
                      <p className="text-sm text-red-200">{issue}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};