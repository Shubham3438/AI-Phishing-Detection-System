/**
 * Type definitions for Phishing Shield API responses and requests
 */

export interface FeatureImpact {
  feature: string;
  value: number | string;
  impact: number;
  direction: 'phishing' | 'safe';
}

export interface ScanResponse {
  url: string;
  risk_score: number; // 0-100
  verdict: 'safe' | 'suspicious' | 'phishing';
  confidence: number; // 0-1
  top_features: FeatureImpact[];
  scan_id: string;
  scanned_at: string;
}

export interface BulkScanResponse {
  scan_id: string;
  total: number;
  completed: number;
  results: ScanResponse[];
  started_at: string;
  completed_at: string | null;
}

export interface ScanHistoryItem {
  scan_id: string;
  url: string;
  risk_score: number;
  verdict: 'safe' | 'suspicious' | 'phishing';
  scanned_at: string;
}

export interface PaginatedHistory {
  total: number;
  items: ScanHistoryItem[];
  has_more: boolean;
}

export interface MetricsResponse {
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  auc_roc: number;
  confusion_matrix?: {
    tp: number;
    fp: number;
    tn: number;
    fn: number;
  };
}

export interface HealthResponse {
  status: 'healthy' | 'unhealthy';
  model_loaded: boolean;
  database_connected: boolean;
  version: string;
}
