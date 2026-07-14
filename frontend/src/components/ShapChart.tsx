/**
 * SHAP Feature Importance Chart Component
 */

import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { FeatureImpact } from '../types';

interface ShapChartProps {
  features: FeatureImpact[];
  title?: string;
}

export const ShapChart: React.FC<ShapChartProps> = ({ features, title = 'Top Features Contributing to Risk' }) => {
  // Sort by impact descending and take top 5
  const topFeatures = [...features]
    .sort((a, b) => b.impact - a.impact)
    .slice(0, 5)
    .map((f) => ({
      ...f,
      displayName: f.feature.replace(/_/g, ' '),
      color: f.direction === 'phishing' ? '#A32D2D' : '#3B6D11',
    }));

  if (topFeatures.length === 0) {
    return (
      <div className="w-full h-96 flex items-center justify-center bg-gray-50 rounded-lg border border-gray-200">
        <p className="text-gray-500">No feature data available</p>
      </div>
    );
  }

  return (
    <div className="w-full">
      <h3 className="text-lg font-semibold mb-4 text-gray-800">{title}</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={topFeatures}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis
            dataKey="displayName"
            angle={-45}
            textAnchor="end"
            height={100}
            fontSize={12}
          />
          <YAxis label={{ value: 'Impact Score', angle: -90, position: 'insideLeft' }} />
          <Tooltip
            contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
            formatter={(value: number) => value.toFixed(3)}
            labelFormatter={(label) => `${label}`}
          />
          <Bar dataKey="impact" radius={[8, 8, 0, 0]}>
            {topFeatures.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {/* Feature details table */}
      <div className="mt-6 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-100">
            <tr>
              <th className="px-4 py-2 text-left">Feature</th>
              <th className="px-4 py-2 text-center">Value</th>
              <th className="px-4 py-2 text-right">Impact</th>
              <th className="px-4 py-2 text-center">Direction</th>
            </tr>
          </thead>
          <tbody>
            {topFeatures.map((feature, idx) => (
              <tr key={idx} className="border-t hover:bg-gray-50">
                <td className="px-4 py-2 font-medium">{feature.displayName}</td>
                <td className="px-4 py-2 text-center text-gray-600">
                  {typeof feature.value === 'number' ? feature.value.toFixed(2) : feature.value}
                </td>
                <td className="px-4 py-2 text-right font-semibold text-gray-800">
                  {(feature.impact * 100).toFixed(1)}%
                </td>
                <td className="px-4 py-2 text-center">
                  <span
                    className={`px-2 py-1 rounded text-xs font-semibold ${
                      feature.direction === 'phishing'
                        ? 'bg-red-100 text-red-700'
                        : 'bg-green-100 text-green-700'
                    }`}
                  >
                    {feature.direction.toUpperCase()}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
