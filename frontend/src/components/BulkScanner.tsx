/**
 * Bulk Scanner Component - Upload CSV and scan multiple URLs
 */

import React, { useRef, useState } from 'react';
import { Upload, AlertCircle, CheckCircle, Clock } from 'lucide-react';

interface BulkScanResult {
  url: string;
  risk_score: number;
  verdict: 'safe' | 'suspicious' | 'phishing';
  status: 'pending' | 'scanning' | 'completed' | 'error';
}

interface BulkScannerProps {
  onScan?: (results: BulkScanResult[]) => void;
}

export const BulkScanner: React.FC<BulkScannerProps> = ({ onScan }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [urls, setUrls] = useState<string[]>([]);
  const [results, setResults] = useState<BulkScanResult[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const text = event.target?.result as string;
        const lines = text.split('\n').filter((line) => line.trim());
        
        // Skip header if present
        let extractedUrls = lines;
        if (lines[0].toLowerCase().includes('url')) {
          extractedUrls = lines.slice(1);
        }

        // Parse URLs (handle CSV format: url or url,label)
        const parsedUrls = extractedUrls
          .map((line) => line.split(',')[0].trim())
          .filter((url) => url.startsWith('http'))
          .slice(0, 50); // Limit to 50 URLs

        if (parsedUrls.length === 0) {
          setError('No valid URLs found in file');
          return;
        }

        setUrls(parsedUrls);
        setResults(parsedUrls.map((url) => ({ url, risk_score: 0, verdict: 'safe', status: 'pending' })));
        setError(null);
      } catch (err) {
        setError('Error parsing file: ' + (err as Error).message);
      }
    };

    reader.readAsText(file);
  };

  const handleStartScan = async () => {
    if (urls.length === 0) {
      setError('No URLs to scan');
      return;
    }

    setIsScanning(true);
    setError(null);

    try {
      // Simulate scanning (in real app, call API)
      for (let i = 0; i < urls.length; i++) {
        setResults((prev) => {
          const updated = [...prev];
          updated[i].status = 'scanning';
          return updated;
        });

        // Simulate API call delay
        await new Promise((resolve) => setTimeout(resolve, 500));

        // Mock result (in real app, call apiClient.scanURL)
        setResults((prev) => {
          const updated = [...prev];
          const score = Math.floor(Math.random() * 100);
          updated[i] = {
            ...updated[i],
            risk_score: score,
            verdict: score < 30 ? 'safe' : score < 70 ? 'suspicious' : 'phishing',
            status: 'completed',
          };
          return updated;
        });
      }

      if (onScan) {
        onScan(results);
      }
    } catch (err) {
      setError('Scanning failed: ' + (err as Error).message);
    } finally {
      setIsScanning(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-4 h-4 text-green-600" />;
      case 'scanning':
        return <Clock className="w-4 h-4 text-blue-600 animate-spin" />;
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-600" />;
      default:
        return <Clock className="w-4 h-4 text-gray-400" />;
    }
  };

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <h3 className="text-lg font-semibold mb-4 text-gray-800">Bulk URL Scanner</h3>

        {/* File upload area */}
        <div
          className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-400 transition-colors cursor-pointer mb-4"
          onClick={() => fileInputRef.current?.click()}
        >
          <Upload className="w-12 h-12 text-gray-400 mx-auto mb-2" />
          <p className="text-sm text-gray-600">
            Click to upload CSV file or drag and drop
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Supports CSV with URL column (max 50 URLs)
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            onChange={handleFileUpload}
            className="hidden"
          />
        </div>

        {/* Error message */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 flex items-gap-2">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        {/* URLs loaded info */}
        {urls.length > 0 && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
            <p className="text-sm text-blue-700">
              ✓ Loaded {urls.length} URLs - Ready to scan
            </p>
          </div>
        )}

        {/* Scan button */}
        <button
          onClick={handleStartScan}
          disabled={urls.length === 0 || isScanning}
          className="w-full bg-blue-600 text-white py-2 rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors mb-4"
        >
          {isScanning ? 'Scanning...' : 'Start Bulk Scan'}
        </button>

        {/* Results table */}
        {results.length > 0 && (
          <div className="mt-6">
            <h4 className="text-sm font-semibold text-gray-700 mb-3">Scan Results</h4>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-3 py-2 text-left">URL</th>
                    <th className="px-3 py-2 text-center">Risk Score</th>
                    <th className="px-3 py-2 text-center">Verdict</th>
                    <th className="px-3 py-2 text-center">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {results.slice(0, 10).map((result, idx) => (
                    <tr key={idx} className="border-t hover:bg-gray-50">
                      <td className="px-3 py-2 text-xs truncate text-gray-600">
                        {result.url}
                      </td>
                      <td className="px-3 py-2 text-center font-medium">{result.risk_score}</td>
                      <td className="px-3 py-2 text-center">
                        <span
                          className={`px-2 py-1 rounded text-xs font-semibold ${
                            result.verdict === 'safe'
                              ? 'bg-green-100 text-green-700'
                              : result.verdict === 'suspicious'
                              ? 'bg-yellow-100 text-yellow-700'
                              : 'bg-red-100 text-red-700'
                          }`}
                        >
                          {result.verdict.toUpperCase()}
                        </span>
                      </td>
                      <td className="px-3 py-2 text-center">{getStatusIcon(result.status)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {results.length > 10 && (
                <p className="text-xs text-gray-500 mt-2">
                  ... and {results.length - 10} more
                </p>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
