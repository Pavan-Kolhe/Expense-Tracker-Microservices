"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Expense, ServiceHealth } from "@/types";
import { api } from "@/lib/api";
import { Navbar } from "@/components/Navbar";
import { AuthModal } from "@/components/AuthModal";
import { SmsSandbox } from "@/components/SmsSandbox";
import { AnalyticsCards } from "@/components/AnalyticsCards";
import { SpendCharts } from "@/components/SpendCharts";
import { ExpenseTable } from "@/components/ExpenseTable";
import { SystemHealthDrawer } from "@/components/SystemHealthDrawer";
import { Zap, ShieldCheck, Database, Layers } from "lucide-react";

// Initial seed data so interviewers immediately see a rich dashboard even before running docker
const INITIAL_SEED_EXPENSES: Expense[] = [
  {
    externalId: "exp-001",
    eventId: "8f731a52-c842-4f61-b6a1-9481231901a1",
    amount: 350.0,
    merchant: "SWIGGY",
    category: "Food & Dining",
    transactionType: "DEBIT",
    paymentMode: "UPI",
    bankName: "HDFC",
    accountRef: "XX4589",
    currency: "INR",
    createdAt: "2026-10-18T14:32:00Z",
  },
  {
    externalId: "exp-002",
    eventId: "4b92c103-128a-4d29-a192-384729104b28",
    amount: 4999.0,
    merchant: "CROMA",
    category: "Shopping",
    transactionType: "DEBIT",
    paymentMode: "CARD",
    bankName: "SBI",
    accountRef: "XX1234",
    currency: "INR",
    createdAt: "2026-10-17T18:15:00Z",
  },
  {
    externalId: "exp-003",
    eventId: "91e84712-9213-4019-b198-482910398f12",
    amount: 85000.0,
    merchant: "INFOSYS",
    category: "Investment & Savings",
    transactionType: "CREDIT",
    paymentMode: "IMPS",
    bankName: "ICICI",
    accountRef: "XX9012",
    currency: "INR",
    createdAt: "2026-10-01T09:00:00Z",
  },
  {
    externalId: "exp-004",
    eventId: "17a94012-3819-4820-91a2-384910294a02",
    amount: 149.0,
    merchant: "UBER INDIA",
    category: "Travel & Mobility",
    transactionType: "DEBIT",
    paymentMode: "UPI",
    bankName: "KOTAK",
    accountRef: "XX7810",
    currency: "INR",
    createdAt: "2026-10-18T11:20:00Z",
  },
  {
    externalId: "exp-005",
    eventId: "65f02918-4910-4820-8192-4910294819a9",
    amount: 1299.0,
    merchant: "AMAZON RETAIL",
    category: "Shopping",
    transactionType: "DEBIT",
    paymentMode: "UPI",
    bankName: "HDFC",
    accountRef: "XX4589",
    currency: "INR",
    createdAt: "2026-10-16T19:40:00Z",
  },
];

export default function Home() {
  const [user, setUser] = useState<string | null>(null);
  const [expenses, setExpenses] = useState<Expense[]>(INITIAL_SEED_EXPENSES);
  const [health, setHealth] = useState<ServiceHealth>({
    auth: false,
    ds: false,
    expense: false,
    kong: false,
  });
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);

  // Initialize Auth state from localStorage
  useEffect(() => {
    const savedUser = api.getUsername();
    if (savedUser) setUser(savedUser);
  }, []);

  // Poll Health & Expenses
  const loadData = useCallback(async () => {
    setIsRefreshing(true);
    try {
      const h = await api.checkHealth();
      setHealth(h);

      if (api.isAuthenticated()) {
        try {
          const remoteExpenses = await api.getExpenses();
          if (remoteExpenses && remoteExpenses.length > 0) {
            setExpenses(remoteExpenses);
          }
        } catch (err: any) {
          if (err?.message === "UNAUTHORIZED") {
            api.clearSession();
            setUser(null);
          }
        }
      }
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 15000);
    return () => clearInterval(interval);
  }, [loadData]);

  const handleAuthSuccess = (username: string) => {
    setUser(username);
    loadData();
  };

  const handleLogout = () => {
    api.clearSession();
    setUser(null);
  };

  const handleExpenseCreated = () => {
    loadData();
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col text-slate-100">
      {/* Navbar */}
      <Navbar
        user={user}
        health={health}
        onOpenAuth={() => setIsAuthModalOpen(true)}
        onLogout={handleLogout}
        onRefresh={loadData}
        isRefreshing={isRefreshing}
      />

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Architectural Highlights Banner */}
        <div className="p-4 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900/90 to-emerald-950/30 border border-slate-800/80 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400 shrink-0">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-slate-100 flex items-center gap-2">
                Production-Hardened Microservices Architecture
                <span className="text-[10px] bg-slate-800 text-slate-300 px-2 py-0.5 rounded font-mono font-normal">
                  SDE Interview Ready
                </span>
              </h1>
              <p className="text-xs text-slate-400 mt-0.5">
                Zero-Trust Kong Gateway · Async Kafka Broker · Microsecond Local NLP Engine · MySQL 8.0 Idempotency
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 self-stretch sm:self-auto justify-end text-xs">
            <div className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 font-mono text-[11px]">
              Sync DB: <span className="text-amber-400">13.76 req/s</span>
            </div>
            <div className="px-3 py-1.5 rounded-lg bg-emerald-950/60 border border-emerald-500/30 text-emerald-300 font-mono text-[11px]">
              Async Ingress: <span className="text-emerald-400 font-bold">714.2 req/s</span>
            </div>
          </div>
        </div>

        {/* Section 1: SMS Ingestion & Kafka Sandbox */}
        <SmsSandbox
          isAuthenticated={Boolean(user)}
          onOpenAuth={() => setIsAuthModalOpen(true)}
          onExpenseCreated={handleExpenseCreated}
        />

        {/* Section 2: Spend Aggregate Cards */}
        <AnalyticsCards expenses={expenses} />

        {/* Section 3: Visual Analytics Charts */}
        <SpendCharts expenses={expenses} />

        {/* Section 4: Transaction Ledger Table */}
        <ExpenseTable
          expenses={expenses}
          onExpenseAdded={handleExpenseCreated}
          isAuthenticated={Boolean(user)}
          onOpenAuth={() => setIsAuthModalOpen(true)}
        />

        {/* Section 5: Architectural Telemetry & Topology */}
        <SystemHealthDrawer health={health} />
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950 py-6 mt-12 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p>
            EventFlow v2.0 · Designed for High-Throughput Financial Ingestion
          </p>
          <div className="flex items-center gap-4 text-slate-400 text-[11px]">
            <span>Spring Boot 3</span>
            <span>·</span>
            <span>Apache Kafka</span>
            <span>·</span>
            <span>Kong Gateway</span>
            <span>·</span>
            <span>Local NLP</span>
            <span>·</span>
            <span>Next.js 16</span>
          </div>
        </div>
      </footer>

      {/* Auth Dialog Modal */}
      <AuthModal
        isOpen={isAuthModalOpen}
        onClose={() => setIsAuthModalOpen(false)}
        onSuccess={handleAuthSuccess}
      />
    </div>
  );
}
