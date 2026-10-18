"use client";

import React from "react";
import { Expense } from "@/types";
import { TrendingDown, TrendingUp, DollarSign, Store, CreditCard, Activity } from "lucide-react";

interface AnalyticsCardsProps {
  expenses: Expense[];
}

export const AnalyticsCards: React.FC<AnalyticsCardsProps> = ({ expenses }) => {
  // Aggregate statistics
  const totalDebit = expenses
    .filter((e) => (e.transactionType || e.transaction_type || "DEBIT").toUpperCase() === "DEBIT")
    .reduce((sum, e) => sum + (Number(e.amount) || 0), 0);

  const totalCredit = expenses
    .filter((e) => (e.transactionType || e.transaction_type) === "CREDIT")
    .reduce((sum, e) => sum + (Number(e.amount) || 0), 0);

  const totalCount = expenses.length;
  const avgDebit = totalCount > 0 ? totalDebit / (expenses.filter(e => (e.transactionType || e.transaction_type || "DEBIT").toUpperCase() === "DEBIT").length || 1) : 0;

  // Merchant frequency
  const merchantCounts: Record<string, number> = {};
  expenses.forEach((e) => {
    const m = e.merchant || "Other";
    merchantCounts[m] = (merchantCounts[m] || 0) + 1;
  });

  const topMerchant = Object.entries(merchantCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || "None";

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* Total Debited */}
      <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-md relative overflow-hidden">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Outflow (Debit)</span>
          <div className="p-2 rounded-xl bg-rose-500/10 text-rose-400">
            <TrendingDown className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3">
          <span className="text-2xl font-bold tracking-tight text-slate-100">
            ₹{totalDebit.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </span>
          <p className="text-xs text-slate-500 mt-1">Total spend recorded</p>
        </div>
      </div>

      {/* Total Credited */}
      <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-md relative overflow-hidden">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Inflow (Credit)</span>
          <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
            <TrendingUp className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3">
          <span className="text-2xl font-bold tracking-tight text-emerald-400">
            ₹{totalCredit.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </span>
          <p className="text-xs text-slate-500 mt-1">Salary & refunds received</p>
        </div>
      </div>

      {/* Top Merchant */}
      <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-md relative overflow-hidden">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Frequent Vendor</span>
          <div className="p-2 rounded-xl bg-teal-500/10 text-teal-400">
            <Store className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3">
          <span className="text-xl font-bold tracking-tight text-slate-100 truncate block">
            {topMerchant}
          </span>
          <p className="text-xs text-slate-500 mt-1">
            {merchantCounts[topMerchant] || 0} transactions
          </p>
        </div>
      </div>

      {/* Average Transaction */}
      <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 shadow-md relative overflow-hidden">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Avg Transaction</span>
          <div className="p-2 rounded-xl bg-indigo-500/10 text-indigo-400">
            <CreditCard className="h-4 w-4" />
          </div>
        </div>
        <div className="mt-3">
          <span className="text-2xl font-bold tracking-tight text-slate-100">
            ₹{avgDebit.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
          </span>
          <p className="text-xs text-slate-500 mt-1">{totalCount} total events ingested</p>
        </div>
      </div>
    </div>
  );
};
