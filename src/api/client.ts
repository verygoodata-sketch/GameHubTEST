import axios from "axios";
export const client = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "/api",
  timeout: 20000,
});
export const token = () => sessionStorage.getItem("gh.jwt");
client.interceptors.request.use((config) => {
  if (token()) config.headers.Authorization = `Bearer ${token()}`;
  return config;
});
client.interceptors.response.use(
  (r) => r,
  (e) => {
    if (axios.isAxiosError(e)) {
      if (
        e.response?.status === 401 &&
        token() &&
        e.config?.headers.Authorization === `Bearer ${token()}` &&
        e.config?.url !== "/login"
      )
        window.dispatchEvent(new Event("session-ended"));
      const msg = e.response?.data?.detail;
      return Promise.reject(
        new Error(
          typeof msg === "string"
            ? msg
            : e.response?.status === 422
              ? "Проверьте введённые данные"
              : "Сервер недоступен. Повторите попытку.",
        ),
      );
    }
    return Promise.reject(e);
  },
);
export function message(e: unknown) {
  return e instanceof Error ? e.message : "Ошибка запроса";
}
