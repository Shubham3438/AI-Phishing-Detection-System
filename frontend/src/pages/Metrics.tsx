/**
 * Metrics Page - Display model performance metrics
 */

import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { Loader, AlertCircle, RefreshCw, TrendingUp } from 'lucide-react';
import { apiClient } from '../api';
import { MetricsResponse } from '../types';

export const Metrics: React.FC = () => {
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadMetrics();
  }, []);

  const loadMetrics = async () => {
    setLoading(true);
    setError(null);

    try {
      const result = await apiClient.getMetrics();
      setMetrics(result);
    } catch (err) {
      setError((err as Error).message || 'Failed to load metrics');
    } finally {
      setLoading(false);
    }
  };

  const formatMetric = (value: number) => (value * 100).toFixed(2);

  const metricsData = metrics
    ? [
        { name: 'Accuracy', value: parseFloat(formatMetric(metrics.accuracy)), color: '#06B6D4' },
        { name: 'Precision', value: parseFloat(formatMetric(metrics.precision)), color: '#8B5CF6' },
        { name: 'Recall', value: parseFloat(formatMetric(metrics.recall)), color: '#EC4899' },
        { name: 'F1-Score', value: parseFloat(formatMetric(metrics.f1_score)), color: '#F59E0B' },
        { name: 'AUC-ROC', value: parseFloat(formatMetric(metrics.auc_roc)), color: '#10B981' },
      ]
    : [];

  const confusionData = metrics?.confusion_matrix
    ? [
        { name: 'TP', value: metrics.confusion_matrix.tp, fill: '#10B981' },
        { name: 'FP', value: metrics.confusion_matrix.fp, fill: '#F59E0B' },
        { name: 'TN', value: metrics.confusion_matrix.tn, fill: '#06B6D4' },
        { name: 'FN', value: metrics.confusion_matrix.fn, fill: '#EF4444' },
      ]
    : [];

  return (
    <div className="min-h-screen pt-12 pb-20 px-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-10 animate-fadeIn">
          <h1 className="text-5xl font-black text-transparent bg-gradient-to-r from-cyan-400 via-purple-500 to-pink-500 bg-clip-text mb-3">
            Model Metrics
          </h1>
          <p className="text-gray-400 text-lg">Phishing detection AI performance & analytics</p>
        </div>

        {/* Refresh Button */}
        <div className="mb-6 flex justify-end">
          <button
            onClick={loadMetrics}
            className="flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-cyan-500 to-purple-600 hover:from-cyan-400 hover:to-purple-500 text-white rounded-xl font-bold transition-all shadow-lg shadow-purple-500/50"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh Metrics
          </button>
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
            <p className="text-gray-300 font-semibold">Loading metrics...</p>
          </div>
        ) : metrics ? (
          <>
            {/* Metrics Cards Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-10">
              {metricsData.map((metric, idx) => (
                <div
                  key={idx}
                  className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-6 hover:shadow-lg hover:shadow-purple-500/20 transition-all duration-300"
                >
                  <div className="flex items-center justify-between mb-4">
                    <p className="text-gray-300 font-semibold text-sm">{metric.name}</p>
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: metric.color }}
                    ></div>
                  </div>
                  <p className="text-4xl font-black text-transparent bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text mb-3">
                    {metric.value.toFixed(1)}%
                  </p>
                  <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-700"
                      style={{
                        width: `${Math.min(metric.value, 100)}%`,
                        backgroundColor: metric.color,
                      }}
                    ></div>
                  </div>
                </div>
              ))}
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-10">
              {/* Performance Chart */}
              <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-8">
                <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-cyan-400" />
                  Performance Metrics
                </h3>
                <ResponsiveContainer width="100%" height={320}>
                  <BarChart data={metricsData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.1)" />
                    <XAxis dataKey="name" stroke="#94A3B8" fontSize={12} />
                    <YAxis
                      stroke="#94A3B8"
                      label={{ value: 'Percentage (%)', angle: -90, position: 'insideLeft', fill: '#94A3B8' }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgba(15, 23, 42, 0.8)',
                        border: '1px solid rgba(139, 92, 246, 0.5)',
                        borderRadius: '8px',
                        color: '#E0F2FE',
                      }}
                      formatter={(value: number) => [`${value.toFixed(2)}%`, 'Score']}
                    />
                    <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                      {metricsData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Confusion Matrix */}
              {confusionData.length > 0 && (
                <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-8">
                  <h3 className="text-xl font-bold text-white mb-6">Confusion Matrix</h3>
                  <ResponsiveContainer width="100%" height={320}>
                    <BarChart data={confusionData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.1)" />
                      <XAxis dataKey="name" stroke="#94A3B8" fontSize={12} />
                      <YAxis stroke="#94A3B8" label={{ value: 'Count', angle: -90, position: 'insideLeft', fill: '#94A3B8' }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: 'rgba(15, 23, 42, 0.8)',
                          border: '1px solid rgba(139, 92, 246, 0.5)',
                          borderRadius: '8px',
                          color: '#E0F2FE',
                        }}
                      />
                      <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                        {confusionData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Detailed Metrics */}
            <div className="bg-gradient-to-br from-slate-800/50 to-slate-900/50 backdrop-blur border border-purple-500/20 rounded-2xl p-8">
              <h3 className="text-xl font-bold text-white mb-8">Detailed Metrics & Explanations</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {metricsData.map((metric, idx) => (
                  <div key={idx} className="border-l-4 pl-6 py-3" style={{ borderColor: metric.color }}>
                    <p className="text-sm text-gray-400 font-semibold mb-2">{metric.name}</p>
                    <p className="text-3xl font-black text-transparent bg-gradient-to-r from-cyan-400 to-purple-500 bg-clip-text">
                      {metric.value.toFixed(2)}%
                    </p>
                    <p className="text-xs text-gray-400 mt-3">
                      {metric.name === 'Accuracy' && 'Overall correctness of predictions'}
                      {metric.name === 'Precision' && 'True positives among predicted positives'}
                      {metric.name === 'Recall' && 'True positives among actual positives'}
                      {metric.name === 'F1-Score' && 'Harmonic mean of precision and recall'}
                      {metric.name === 'AUC-ROC' && 'Area under the ROC curve'}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
};
