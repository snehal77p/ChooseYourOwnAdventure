import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8001",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const signup = (data) => api.post("/signup", data);
export const login = (data) => api.post("/login", data);
export const getMe = () => api.get("/me");
export const startGame = () => api.post("/start-game");
export const nextStory = (choice) => api.post("/next-story", { choice });

export default api;
