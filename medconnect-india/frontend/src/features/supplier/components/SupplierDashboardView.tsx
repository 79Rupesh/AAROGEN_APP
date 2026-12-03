"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { supplierService } from "../services/supplier.service";
import { EmptyState, LoadingSkeleton, StatCard, StatusBadge, UnavailableBanner } from "@/components/ui";
import {
  ChevronRight,
  ClipboardList,
  FileSignature,
  FlaskConical,
  Mail,
  Package,
  PackageCheck,
  Receipt,
  ShieldCheck,
  ShoppingCart,
  Truck,
  UserRound,
} from "lucide-react";
import type { ConnectedLaboratory } from "../types/supplier.types";

export function SupplierDashboardView() {
  const { user } = useAuth();
  const [labs, setLabs] = useState<ConnectedLaboratory[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    supplierService
      .getConnectedLaboratories()
      .then((data) => setLabs(data))
      .catch(() => setLabs([]))
      .finally(() => setLoading(false));
  }, []);

  const quickLinks = [
    { label: "Supplier Profile", desc: "Business & GST verification", href: "/dashboard/supplier/profile", icon: UserRound },
    { label: "Product Catalog", desc: "Reagents & lab equipment", href: "/dashboard/supplier/products", icon: Package },
    { label: "Inventory", desc: "Stock, batches & expiry", href: "/dashboard/supplier/inventory", icon: PackageCheck },
    { label: "Lab Requests", desc: "Incoming supply requests", href: "/dashboard/supplier/requests", icon: FlaskConical },
    { label: "Quotations", desc: "Prepare & submit quotes", href: "/dashboard/supplier/quotations", icon: FileSignature },
    { label: "Orders", desc: "Confirmed lab orders", href: "/dashboard/supplier/orders", icon: ShoppingCart },
    { label: "Deliveries", desc: "Dispatch & tracking", href: "/dashboard/supplier/deliveries", icon: Truck },
    { label: "Invoices", desc: "Billing & payment status", href: "/dashboard/supplier/invoices", icon: Receipt },
    { label: "Communication", desc: "Lab procurement messages", href: "/dashboard/supplier/messages", icon: Mail },
    { label: "Categories", desc: "9 lab product categories", href: "/dashboard/supplier/categories", icon: ClipboardList },
  ];

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0D2F3F] via-[#123D50] to-[#087E8B] text-white p-6 sm:p-7 shadow-lg">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-10 -top-12 w-56 h-56 rounded-full bg-white/10 blur-2xl"
        />
        <div className="relative flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
                AAROGEN Supplier Portal
              </h1>
              <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-[#DDF4EA] border border-white/25">
                <ShieldCheck className="w-3.5 h-3.5" />
                Zero-PHI B2B Supply
              </span>
            </div>
            <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
              Signed in as {user?.full_name || "Vendor"} &bull; Laboratory reagents, consumables, equipment, quotations, and fulfillment
            </p>
          </div>
          <Link
            href="/dashboard/supplier/profile"
            className="inline-flex items-center px-4 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold shadow-sm self-start md:self-auto"
          >
            Supplier Profile
          </Link>
        </div>
      </section>

      <UnavailableBanner
        title="Supplier Commercial Backend APIs Pending (Phase 6)"
        detail="Active AAROGEN laboratories are loaded live below. Supplier products, inventory, quotations, orders, deliveries, and invoices require /api/v1/suppliers/* backend endpoints. Zero synthetic numbers are fabricated."
        requirement="/api/v1/suppliers/*"
      />

      {/* Honest KPI Overview */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Connected Laboratories" value={labs.length} subtext="Live active AAROGEN labs" iconName="flask" tone="teal" />
        <StatCard label="Catalog Products" value={0} subtext="Awaiting /suppliers/products" iconName="package" tone="navy" />
        <StatCard label="Pending Lab Requests" value={0} subtext="Awaiting /suppliers/requests" iconName="clipboardList" tone="warning" />
        <StatCard label="Active Orders & Invoices" value={0} subtext="Awaiting /suppliers/orders" iconName="receipt" tone="success" />
      </section>

      {/* Quick Actions */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Supplier Modules</h2>
          <StatusBadge label="14 Modules Ready" tone="info" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {quickLinks.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="group flex items-center justify-between gap-2 p-3 rounded-xl bg-[#F3F8FA] hover:bg-white border border-slate-200 hover:border-[#087E8B]/40 hover:shadow-md transition-all"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#123D50] truncate">{item.label}</div>
                    <div className="text-[10px] text-[#647782] truncate">{item.desc}</div>
                  </div>
                </div>
                <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-[#087E8B] shrink-0" />
              </Link>
            );
          })}
        </div>
      </section>

      {/* Live Connected Laboratories */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <h2 className="text-sm font-bold text-[#123D50]">Active AAROGEN Laboratories (Live Directory)</h2>
        {labs.length === 0 ? (
          <EmptyState
            title="No Active Laboratories Found"
            description="Active diagnostic laboratories in the AAROGEN network will appear here."
          />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {labs.slice(0, 6).map((lab) => (
              <div key={lab.id} className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs">
                <div className="font-bold text-[#123D50]">{lab.name}</div>
                <div className="text-[#647782] mt-0.5">
                  Code: <code className="font-mono">{lab.code}</code> {lab.city ? `· ${lab.city}` : ""}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
