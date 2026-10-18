"use client";

import React, { useState, useRef, useEffect } from "react";
import { Expense } from "@/types";
import { api } from "@/lib/api";
import {
  Search,
  Plus,
  Filter,
  CreditCard,
  Building,
  ArrowUpRight,
  ArrowDownLeft,
  X,
  AlertCircle,
  Clock,
  Layers,
} from "lucide-react";

interface ExpenseTableProps {
  expenses: Expense[];
  onExpenseAdded: () => void;
  isAuthenticated: boolean;
  onOpenAuth: () => void;
}

export const ExpenseTable: React.FC<ExpenseTableProps> = ({
  expenses,
  onExpenseAdded,
  isAuthenticated,
  onOpenAuth,
}) => {
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);

  // Manual Add State
  const addDialogRef = useRef<HTMLDialogElement>(null);
  const [amount, setAmount] = useState("");
  const [merchant, setMerchant] = useState("");
  const [category, setCategory] = useState("Food & Dining");
  const [transactionType, setTransactionType] = useState<"DEBIT" | "CREDIT">("DEBIT");
  const [paymentMode, setPaymentMode] = useState("UPI");
  const [bankName, setBankName] = useState("HDFC");
  const [accountRef, setAccountRef] = useState("XX1234");
  const [ingestionMode, setIngestionMode] = useState<"async" | "sync">("async");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    const dialog = addDialogRef.current;
    if (!dialog) return;
    if (isAddModalOpen) {
      if (!dialog.open) dialog.showModal();
    } else {
      if (dialog.open) dialog.close();
    }
  }, [isAddModalOpen]);

  const handleOpenAddModal = () => {
    if (!isAuthenticated) {
      onOpenAuth();
      return;
    }
    setFormError(null);
    setIsAddModalOpen(true);
  };

  const handleCloseAddModal = () => {
    setIsAddModalOpen(false);
    setFormError(null);
  };

  const handleAddSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setIsSubmitting(true);

    const parsedAmount = parseFloat(amount);
    if (isNaN(parsedAmount) || parsedAmount <= 0) {
      setFormError("Please enter a valid positive amount.");
      setIsSubmitting(false);
      return;
    }

    const payload: Partial<Expense> = {
      amount: parsedAmount,
      currency: "INR",
      merchant: merchant || "Manual Entry",
      category,
      transactionType,
      transaction_type: transactionType,
      paymentMode,
      payment_mode: paymentMode,
      bankName,
      bank_name: bankName,
      accountRef,
      account_ref: accountRef,
    };

    try {
      if (ingestionMode === "async") {
        await api.addExpenseAsync(payload);
      } else {
        await api.addExpenseSync(payload);
      }
      setIsAddModalOpen(false);
      setAmount("");
      setMerchant("");
      onExpenseAdded();
    } catch (err: any) {
      setFormError(err?.message || "Failed to persist expense.");
    } finally {
      setIsSubmitting(false);
    }
  };

  // Filtering
  const filtered = expenses.filter((e) => {
    const m = (e.merchant || "").toLowerCase();
    const b = (e.bankName || e.bank_name || "").toLowerCase();
    const cat = (e.category || "").toLowerCase();
    const ref = (e.accountRef || e.account_ref || "").toLowerCase();
    const q = search.toLowerCase();

    const matchesSearch = !q || m.includes(q) || b.includes(q) || cat.includes(q) || ref.includes(q);
    const matchesCategory = categoryFilter === "ALL" || (e.category || "General") === categoryFilter;
    const itemType = (e.transactionType || e.transaction_type || "DEBIT").toUpperCase();
    const matchesType = typeFilter === "ALL" || itemType === typeFilter;

    return matchesSearch && matchesCategory && matchesType;
  });

  const categories = Array.from(new Set(expenses.map((e) => e.category || "General"))).filter(Boolean);

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 sm:p-7 shadow-md">
      {/* Table Header & Search Controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-slate-800">
        <div>
          <h3 className="text-base font-bold text-slate-100">Transaction Ledger</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Idempotent events verified via MySQL unique constraint & Kafka offset tracking
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:gap-3">
          {/* Search */}
          <div className="relative flex-1 sm:w-60">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search merchant, bank..."
              className="w-full pl-8 pr-3 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500"
            />
          </div>

          {/* Category Filter */}
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-300 focus:outline-none focus:border-emerald-500"
          >
            <option value="ALL">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          {/* Type Filter */}
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="px-2.5 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-300 focus:outline-none focus:border-emerald-500"
          >
            <option value="ALL">All Types</option>
            <option value="DEBIT">Debit</option>
            <option value="CREDIT">Credit</option>
          </select>

          {/* Add Manual Button */}
          <button
            onClick={handleOpenAddModal}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-xs transition-colors"
          >
            <Plus className="h-3.5 w-3.5 stroke-[2.5]" />
            <span>Manual Entry</span>
          </button>
        </div>
      </div>

      {/* Table Content */}
      <div className="mt-4 overflow-x-auto">
        {filtered.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-500">
            No transactions match the selected filters.
          </div>
        ) : (
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/50 text-[10px] uppercase font-semibold text-slate-500 border-b border-slate-800/80">
              <tr>
                <th className="py-3 px-3">Merchant / Source</th>
                <th className="py-3 px-3">Category</th>
                <th className="py-3 px-3">Type</th>
                <th className="py-3 px-3">Mode & Bank</th>
                <th className="py-3 px-3">Account</th>
                <th className="py-3 px-3">Event ID</th>
                <th className="py-3 px-3 text-right">Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {filtered.map((item, idx) => {
                const isCredit = (item.transactionType || item.transaction_type) === "CREDIT";
                const displayEventId = item.eventId || item.event_id || item.externalId || "sync-entry";

                return (
                  <tr key={idx} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 px-3 font-medium text-slate-100 flex items-center gap-2">
                      <div className={`p-1 rounded-md ${isCredit ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"}`}>
                        {isCredit ? <ArrowDownLeft className="h-3 w-3" /> : <ArrowUpRight className="h-3 w-3" />}
                      </div>
                      <span className="truncate max-w-[140px]">{item.merchant || "Unknown"}</span>
                    </td>
                    <td className="py-3 px-3">
                      <span className="px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 text-[11px] font-medium border border-slate-700/50">
                        {item.category || "General"}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <span className={`font-semibold ${isCredit ? "text-emerald-400" : "text-slate-400"}`}>
                        {isCredit ? "CREDIT" : "DEBIT"}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-slate-400">
                      <span>{item.paymentMode || item.payment_mode || "UPI"}</span>
                      <span className="mx-1 text-slate-600">·</span>
                      <span className="text-slate-300">{item.bankName || item.bank_name || "Bank"}</span>
                    </td>
                    <td className="py-3 px-3 font-mono text-[11px] text-slate-400">
                      {item.accountRef || item.account_ref || "XX****"}
                    </td>
                    <td className="py-3 px-3 font-mono text-[10px] text-slate-500" title={displayEventId}>
                      {displayEventId.slice(0, 8)}...
                    </td>
                    <td className={`py-3 px-3 text-right font-bold text-sm ${isCredit ? "text-emerald-400" : "text-slate-100"}`}>
                      {isCredit ? "+" : "-"}₹{Number(item.amount).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Manual Add Expense Modal (<dialog>) */}
      <dialog
        ref={addDialogRef}
        onClose={handleCloseAddModal}
        className="backdrop:bg-slate-950/80 backdrop:backdrop-blur-sm bg-transparent p-0 rounded-2xl shadow-2xl max-w-md w-full border border-slate-800 text-slate-100"
      >
        <div className="bg-slate-900 p-6 sm:p-7 rounded-2xl relative">
          <div className="flex items-center justify-between pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-lg font-bold text-slate-100">Add Manual Expense</h3>
              <p className="text-xs text-slate-400">Directly evaluate Sync vs Async Kafka pipeline</p>
            </div>
            <button
              onClick={handleCloseAddModal}
              className="p-1.5 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {formError && (
            <div className="my-3 p-3 rounded-lg bg-rose-950/50 border border-rose-500/30 text-xs text-rose-300 flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{formError}</span>
            </div>
          )}

          <form onSubmit={handleAddSubmit} className="mt-4 space-y-3.5 text-xs">
            {/* Architectural Pipeline Toggle */}
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-[10px] font-semibold text-slate-400 uppercase tracking-wide block mb-2">
                Ingestion Mode (W3 Benchmark Demo):
              </span>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setIngestionMode("async")}
                  className={`p-2 rounded-lg border text-left transition-all ${
                    ingestionMode === "async"
                      ? "bg-emerald-500/20 border-emerald-500/50 text-emerald-300 font-semibold"
                      : "bg-slate-900 border-slate-800 text-slate-400"
                  }`}
                >
                  <p className="flex items-center gap-1.5 text-xs">
                    <Layers className="h-3.5 w-3.5" />
                    Async (Kafka)
                  </p>
                  <p className="text-[10px] opacity-70 mt-0.5">714 req/s · Non-blocking</p>
                </button>

                <button
                  type="button"
                  onClick={() => setIngestionMode("sync")}
                  className={`p-2 rounded-lg border text-left transition-all ${
                    ingestionMode === "sync"
                      ? "bg-amber-500/20 border-amber-500/50 text-amber-300 font-semibold"
                      : "bg-slate-900 border-slate-800 text-slate-400"
                  }`}
                >
                  <p className="flex items-center gap-1.5 text-xs">
                    <Clock className="h-3.5 w-3.5" />
                    Sync (Direct DB)
                  </p>
                  <p className="text-[10px] opacity-70 mt-0.5">13 req/s · Pool locked</p>
                </button>
              </div>
            </div>

            <div>
              <label htmlFor="exp-amount" className="block text-slate-300 mb-1 font-medium">
                Amount (INR)
              </label>
              <input
                id="exp-amount"
                type="number"
                step="0.01"
                required
                inputMode="decimal"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="250.00"
                className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label htmlFor="exp-merchant" className="block text-slate-300 mb-1 font-medium">
                Merchant / Entity
              </label>
              <input
                id="exp-merchant"
                type="text"
                required
                value={merchant}
                onChange={(e) => setMerchant(e.target.value)}
                placeholder="e.g. Swiggy, Netflix, Amazon"
                className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="exp-category" className="block text-slate-300 mb-1 font-medium">
                  Category
                </label>
                <select
                  id="exp-category"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 focus:outline-none focus:border-emerald-500"
                >
                  <option value="Food & Dining">Food & Dining</option>
                  <option value="Shopping">Shopping</option>
                  <option value="Travel & Mobility">Travel & Mobility</option>
                  <option value="Utilities & Bills">Utilities & Bills</option>
                  <option value="Entertainment">Entertainment</option>
                  <option value="Health & Wellness">Health & Wellness</option>
                  <option value="Investment & Savings">Investment & Savings</option>
                  <option value="General">General</option>
                </select>
              </div>

              <div>
                <label htmlFor="exp-type" className="block text-slate-300 mb-1 font-medium">
                  Transaction Type
                </label>
                <select
                  id="exp-type"
                  value={transactionType}
                  onChange={(e) => setTransactionType(e.target.value as any)}
                  className="w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 focus:outline-none focus:border-emerald-500"
                >
                  <option value="DEBIT">Debit (Outflow)</option>
                  <option value="CREDIT">Credit (Inflow)</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label htmlFor="exp-mode" className="block text-slate-300 mb-1 font-medium">
                  Mode
                </label>
                <input
                  id="exp-mode"
                  type="text"
                  value={paymentMode}
                  onChange={(e) => setPaymentMode(e.target.value)}
                  className="w-full px-2.5 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 focus:outline-none focus:border-emerald-500"
                />
              </div>
              <div>
                <label htmlFor="exp-bank" className="block text-slate-300 mb-1 font-medium">
                  Bank
                </label>
                <input
                  id="exp-bank"
                  type="text"
                  value={bankName}
                  onChange={(e) => setBankName(e.target.value)}
                  className="w-full px-2.5 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 focus:outline-none focus:border-emerald-500"
                />
              </div>
              <div>
                <label htmlFor="exp-ref" className="block text-slate-300 mb-1 font-medium">
                  Account Ref
                </label>
                <input
                  id="exp-ref"
                  type="text"
                  value={accountRef}
                  onChange={(e) => setAccountRef(e.target.value)}
                  className="w-full px-2.5 py-2 bg-slate-950 border border-slate-800 rounded-lg text-slate-100 focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full mt-3 py-2.5 px-4 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm transition-all disabled:opacity-50"
            >
              {isSubmitting ? "Dispatching to Gateway..." : "Record Transaction"}
            </button>
          </form>
        </div>
      </dialog>
    </div>
  );
};
