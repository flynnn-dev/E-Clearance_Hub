import axios from "axios";
import { TOKEN_KEY } from "../features/auth/token";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000",
  headers: {
    Accept: "application/json",
  },
  timeout: 8000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  const isLogin = config.url?.includes("/api/auth/login/");
  if (token && !isLogin) {
    config.headers.set("Authorization", `Token ${token}`);
  }
  return config;
});

export default api;
