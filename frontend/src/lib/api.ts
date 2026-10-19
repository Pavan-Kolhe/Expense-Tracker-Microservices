import { AuthResponse, Expense, SmsParseResponse, EventStatusResponse, ServiceHealth } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_KONG_URL || "http://localhost:8000";

class ApiService {
  private token: string | null = null;
  private username: string | null = null;

  constructor() {
    if (typeof window !== "undefined") {
      this.token = localStorage.getItem("eventflow_token");
      this.username = localStorage.getItem("eventflow_user");
    }
  }

  setSession(token: string, username: string) {
    this.token = token;
    this.username = username;
    if (typeof window !== "undefined") {
      localStorage.setItem("eventflow_token", token);
      localStorage.setItem("eventflow_user", username);
    }
  }

  clearSession() {
    this.token = null;
    this.username = null;
    if (typeof window !== "undefined") {
      localStorage.removeItem("eventflow_token");
      localStorage.removeItem("eventflow_user");
    }
  }

  getToken(): string | null {
    if (!this.token && typeof window !== "undefined") {
      this.token = localStorage.getItem("eventflow_token");
    }
    return this.token;
  }

  getUsername(): string | null {
    if (!this.username && typeof window !== "undefined") {
      this.username = localStorage.getItem("eventflow_user");
    }
    return this.username;
  }

  isAuthenticated(): boolean {
    return Boolean(this.getToken());
  }

  private getAuthHeaders(): HeadersInit {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      Accept: "application/json",
    };
    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  // --- Auth Endpoints ---
  async login(username: string, password: string): Promise<AuthResponse> {
    const res = await fetch(`${API_BASE}/auth/v1/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (!res.ok) {
      const errText = await res.text();
      throw new Error(errText || "Invalid username or password");
    }

    const data: AuthResponse = await res.json();
    if (data.accessToken) {
      this.setSession(data.accessToken, username);
    }
    return data;
  }

  async signup(data: {
    username: string;
    password: string;
    firstName?: string;
    lastName?: string;
    email?: string;
  }): Promise<AuthResponse> {
    const res = await fetch(`${API_BASE}/auth/v1/signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    if (!res.ok) {
      const errText = await res.text();
      throw new Error(errText || "Signup failed");
    }

    const result: AuthResponse = await res.json();
    if (result.accessToken) {
      this.setSession(result.accessToken, data.username);
    }
    return result;
  }

  // --- Expense Endpoints ---
  async getExpenses(): Promise<Expense[]> {
    const res = await fetch(`${API_BASE}/expense/v1/getExpense`, {
      method: "GET",
      headers: this.getAuthHeaders(),
    });

    if (!res.ok) {
      if (res.status === 401 || res.status === 403) {
        throw new Error("UNAUTHORIZED");
      }
      return [];
    }

    return await res.json();
  }

  async addExpenseSync(expense: Partial<Expense>, signal?: AbortSignal): Promise<boolean> {
    const res = await fetch(`${API_BASE}/expense/v1/addExpense`, {
      method: "POST",
      headers: this.getAuthHeaders(),
      body: JSON.stringify(expense),
      signal,
    });

    if (!res.ok) {
      throw new Error("Failed to add expense synchronously");
    }

    return await res.json();
  }

  async addExpenseAsync(expense: Partial<Expense>, signal?: AbortSignal): Promise<{ event_id: string; status: string }> {
    const res = await fetch(`${API_BASE}/expense/v1/addExpenseAsync`, {
      method: "POST",
      headers: this.getAuthHeaders(),
      body: JSON.stringify(expense),
      signal,
    });

    if (!res.ok) {
      throw new Error("Failed to dispatch async expense");
    }

    return await res.json();
  }

  async getEventStatus(eventId: string): Promise<EventStatusResponse> {
    const res = await fetch(`${API_BASE}/expense/v1/status/${eventId}`, {
      method: "GET",
      headers: this.getAuthHeaders(),
    });

    if (!res.ok) {
      return { event_id: eventId, status: "NOT_FOUND" };
    }

    return await res.json();
  }

  // --- DS Service (NLP Ingestion) ---
  async parseSmsMessage(message: string, eventId?: string): Promise<SmsParseResponse> {
    const t0 = performance.now();
    const res = await fetch(`${API_BASE}/v1/ds/message`, {
      method: "POST",
      headers: this.getAuthHeaders(),
      body: JSON.stringify({ message, event_id: eventId }),
    });

    const elapsed = Math.round((performance.now() - t0) * 10) / 10;

    if (!res.ok) {
      const err = await res.text();
      return {
        event_id: eventId || "n/a",
        status: "REJECTED",
        error: err || "Message rejected by filter/NLP engine",
        latency_ms: elapsed,
      };
    }

    const data = await res.json();
    return {
      ...data,
      latency_ms: elapsed,
    };
  }

  // --- System Health Telemetry ---
  async checkHealth(): Promise<ServiceHealth> {
    const checkEndpoint = async (url: string): Promise<boolean> => {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 2000);
        const res = await fetch(url, { signal: controller.signal });
        clearTimeout(timeoutId);
        return res.ok;
      } catch {
        return false;
      }
    };

    const [auth, ds, expense] = await Promise.all([
      checkEndpoint(`${API_BASE}/auth/health`),
      checkEndpoint(`${API_BASE}/ds/health`),
      checkEndpoint(`${API_BASE}/expense/health`),
    ]);

    return {
      kong: auth || ds || expense, // If any route responds via 8000, Kong is up
      auth,
      ds,
      expense,
    };
  }
}

export const api = new ApiService();
