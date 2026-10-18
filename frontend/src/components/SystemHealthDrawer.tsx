"use client";

import React from "react";
import { ServiceHealth } from "@/types";
import { Server, ShieldCheck, Cpu, Database, CheckCircle, AlertTriangle, Layers, Zap } from "lucide-react";

interface SystemHealthDrawerProps {
  health: ServiceHealth;
}

export const SystemHealthDrawer: React.FC<SystemHealthDrawerProps> = ({ health }) => {
  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 sm:p-6 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-indigo-500/10 text-indigo-400">
            <Server className="h-4 w-4" />
          </div>
          <h3 className="text-sm font-bold text-slate-100">Microservice Topology & Gateway Status</h3>
        </div>
        <span className="text-[11px] text-slate-400 font-mono">
          Docker Compose · Kong DB-less v3.9
        </span>
      </div>

      <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {/* Kong Gateway */}
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
              <ShieldCheck className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-200">Kong Gateway</p>
              <p className="text-[10px] text-slate-500 font-mono">:8000 · JWT Verified</p>
            </div>
          </div>
          <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
            health.kong ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"
          }`}>
            {health.kong ? "ONLINE" : "OFFLINE"}
          </span>
        </div>

        {/* DS Service */}
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-teal-500/10 text-teal-400">
              <Cpu className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-200">dsService (NLP)</p>
              <p className="text-[10px] text-slate-500 font-mono">:8010 · 0.12ms p50</p>
            </div>
          </div>
          <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
            health.ds ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"
          }`}>
            {health.ds ? "ONLINE" : "STANDBY"}
          </span>
        </div>

        {/* Expense Service */}
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-400">
              <Layers className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-200">Expense Service</p>
              <p className="text-[10px] text-slate-500 font-mono">:9820 · Spring Boot</p>
            </div>
          </div>
          <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
            health.expense ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"
          }`}>
            {health.expense ? "ONLINE" : "STANDBY"}
          </span>
        </div>

        {/* Kafka & MySQL */}
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-amber-500/10 text-amber-400">
              <Database className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-200">Kafka & MySQL</p>
              <p className="text-[10px] text-slate-500 font-mono">:9092 · KRaft Cluster</p>
            </div>
          </div>
          <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400">
            DURABLE
          </span>
        </div>
      </div>
    </div>
  );
};
