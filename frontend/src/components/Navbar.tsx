"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ServiceHealth } from "@/types";
import { Activity, ShieldCheck, User, LogOut, RefreshCw, Zap, Gauge, LayoutDashboard } from "lucide-react";

interface NavbarProps {
  user: string | null;
  health: ServiceHealth;
  onOpenAuth: () => void;
  onLogout: () => void;
  onRefresh: () => void;
  isRefreshing: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({
  user,
  health,
  onOpenAuth,
  onLogout,
  onRefresh,
  isRefreshing,
}) => {
  const pathname = usePathname();
  const isHealthy = health.kong && health.expense && health.ds;

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-800 bg-slate-950/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand & Nav Tabs */}
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-600 flex items-center justify-center shadow-lg shadow-emerald-500/20 group-hover:scale-105 transition-transform">
              <Zap className="h-5 w-5 text-slate-950 stroke-[2.5]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-lg text-slate-100 tracking-tight">EventFlow</span>
                <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  v2.0
                </span>
              </div>
            </div>
          </Link>

          {/* Navigation Links */}
          <nav className="hidden sm:flex items-center gap-1.5 bg-slate-900/60 p-1 rounded-xl border border-slate-800">
            <Link
              href="/"
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                pathname === "/"
                  ? "bg-slate-800 text-emerald-400 shadow-sm"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
              }`}
            >
              <LayoutDashboard className="h-3.5 w-3.5" />
              <span>User Dashboard</span>
            </Link>

            <Link
              href="/benchmarks"
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                pathname === "/benchmarks"
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 shadow-sm"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
              }`}
            >
              <Gauge className="h-3.5 w-3.5 text-emerald-400" />
              <span>Stress & Benchmarks</span>
              <span className="text-[9px] bg-emerald-500/20 text-emerald-300 px-1 py-0.2 rounded font-mono font-bold">
                51.9x
              </span>
            </Link>
          </nav>
        </div>

        {/* System Health Indicator & Actions */}
        <div className="flex items-center gap-3 sm:gap-4">
          {/* Health Pill */}
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-slate-800 bg-slate-900/60 text-xs">
            <span
              className={`h-2 w-2 rounded-full ${
                isHealthy
                  ? "bg-emerald-500 shadow-sm shadow-emerald-500 animate-pulse"
                  : health.kong
                  ? "bg-amber-400"
                  : "bg-rose-500"
              }`}
            />
            <span className="text-slate-300 hidden md:inline">
              {isHealthy ? "Cluster Healthy" : health.kong ? "Partial Outage" : "Gateway Offline"}
            </span>
            <span className="text-slate-500 text-[10px] font-mono">:8000</span>
          </div>

          {/* Refresh Button */}
          <button
            onClick={onRefresh}
            disabled={isRefreshing}
            className="p-2 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded-lg transition-colors disabled:opacity-50"
            title="Refresh Ledger"
          >
            <RefreshCw className={`h-4 w-4 ${isRefreshing ? "animate-spin text-emerald-400" : ""}`} />
          </button>

          {/* User Auth Info */}
          {user ? (
            <div className="flex items-center gap-3 pl-2 border-l border-slate-800">
              <div className="flex items-center gap-2 text-sm text-slate-200">
                <div className="h-7 w-7 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-xs font-semibold text-emerald-400">
                  {user.slice(0, 2).toUpperCase()}
                </div>
                <span className="font-medium hidden sm:inline max-w-[120px] truncate">{user}</span>
              </div>
              <button
                onClick={onLogout}
                className="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                title="Log Out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-medium text-xs sm:text-sm transition-all shadow-md shadow-emerald-500/20"
            >
              <User className="h-4 w-4" />
              <span>Sign In / Demo</span>
            </button>
          )}
        </div>
      </div>

      {/* Mobile Nav Bar */}
      <div className="sm:hidden px-4 py-2 border-t border-slate-800/80 bg-slate-950/95 flex items-center justify-around">
        <Link
          href="/"
          className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg ${
            pathname === "/" ? "bg-slate-800 text-emerald-400" : "text-slate-400"
          }`}
        >
          <LayoutDashboard className="h-3.5 w-3.5" />
          <span>Dashboard</span>
        </Link>
        <Link
          href="/benchmarks"
          className={`flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg ${
            pathname === "/benchmarks" ? "bg-emerald-500/20 text-emerald-300" : "text-slate-400"
          }`}
        >
          <Gauge className="h-3.5 w-3.5 text-emerald-400" />
          <span>Stress & Benchmarks</span>
        </Link>
      </div>
    </header>
  );
};
