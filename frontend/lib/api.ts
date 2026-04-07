import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000",
});

export const getMarkets = () => api.get("/markets");
export const getPaperTrades = () => api.get("/paper-trades");
export const getHealth = () => api.get("/health");

export default api;
