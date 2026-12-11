import { apiFetch } from "./client";

export const bookingSandbox = import.meta.env.MODE === "lab002";
export const appointments = "/lab-booking";
export const branchPath = (lab: string, site: string) => appointments + "/labs/" + lab + "/branches/" + site;
export const amount = (n: string | number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(n));
export const localTime = (s: string, zone: string) => new Date(s).toLocaleString("en-IN", { timeZone: zone, dateStyle: "medium", timeStyle: "short" });

export interface Offer { code: string; name: string; price: string | number; home: boolean; component_codes: string[] | null }
export interface Profile {
  city: string; district: string; pin: string; address: string; contact: string; email: string | null;
  timezone: string; opens: string; closes: string; weekdays: number[]; holidays: string[];
  closed: boolean; capacity: number; cutoff_minutes: number; minutes: number; service_pins: string[];
  collection_fee: string; latitude: number | null; longitude: number | null;
}
export interface Branch { lab: string; site: string; branch: string; laboratory: string; profile: Profile; distance_km: number | null; catalog: Offer[] }
export interface Quote { timezone: string; total: string; fee: string; slots: { starts: string; ends: string }[] }
export interface Appointment {
  id: string; reference: string; status: string; lab: string; site: string; method: string; starts: string;
  ends?: string; timezone: string; total: string; fee: string; items: Offer[]; order_id: string | null;
}
export const send = <T,>(path: string, data: unknown, method = "POST") => apiFetch<T>(path, { method, body: JSON.stringify(data) });
export const message = (err: unknown) => err instanceof Error ? err.message : "Request failed.";

