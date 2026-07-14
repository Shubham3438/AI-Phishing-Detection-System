import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const scanUrl = async (url: string) => {
  const response = await axios.post(`${API_URL}/api/scan`, { url });
  return response.data;
};

export const apiClient = {
  health: async () => {
    const response = await axios.get(`${API_URL}/health`);
    return response.data;
  },

  scanUrl: async (url: string) => {
    const response = await axios.post(`${API_URL}/api/scan`, { url });
    return response.data;
  },

  getHistory: async () => {
    const response = await axios.get(`${API_URL}/api/history`);
    return response.data;
  },

  getMetrics: async () => {
    const response = await axios.get(`${API_URL}/api/metrics`);
    return response.data;
  },
};