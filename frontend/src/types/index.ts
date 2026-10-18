export interface Expense {
  externalId?: string;
  eventId?: string;
  event_id?: string;
  amount: number;
  userId?: string;
  user_id?: string;
  merchant?: string;
  currency?: string;
  category?: string;
  transactionType?: string;
  transaction_type?: string;
  paymentMode?: string;
  payment_mode?: string;
  accountRef?: string;
  account_ref?: string;
  bankName?: string;
  bank_name?: string;
  createdAt?: string;
  created_at?: string;
}

export interface AuthResponse {
  accessToken?: string;
  token?: string;
  userId?: string;
  error?: string;
}

export interface ParsedSmsData {
  amount?: number;
  currency?: string;
  merchant?: string;
  category?: string;
  transaction_type?: string;
  payment_mode?: string;
  account_ref?: string;
  bank_name?: string;
  pii_masked?: boolean;
}

export interface SmsParseResponse {
  event_id: string;
  status: "QUEUED_TO_KAFKA" | "PROCESSING" | "REJECTED";
  parsed?: ParsedSmsData;
  error?: string;
  latency_ms?: number;
}

export interface EventStatusResponse {
  event_id: string;
  status: "PROCESSING" | "COMPLETED" | "NOT_FOUND" | "FORBIDDEN";
  error?: string;
}

export interface ServiceHealth {
  auth: boolean;
  ds: boolean;
  expense: boolean;
  kong: boolean;
}
