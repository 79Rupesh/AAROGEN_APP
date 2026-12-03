"use client";

import React, { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

export function FormField({
  id,
  label,
  hint,
  error,
  required,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-xs font-semibold text-[#172B36]">
        {label} {required && <span className="text-rose-600">*</span>}
      </label>
      {children}
      {hint && !error && <p className="text-[11px] text-[#647782]">{hint}</p>}
      {error && <p className="text-[11px] text-rose-700 font-medium">{error}</p>}
    </div>
  );
}

export function PasswordField({
  id,
  label,
  value,
  onChange,
  placeholder = "Enter password",
  required = true,
  autoComplete = "current-password",
  minLength,
  hint,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (val: string) => void;
  placeholder?: string;
  required?: boolean;
  autoComplete?: string;
  minLength?: number;
  hint?: string;
}) {
  const [visible, setVisible] = useState(false);

  return (
    <FormField id={id} label={label} required={required} hint={hint}>
      <div className="relative">
        <input
          id={id}
          type={visible ? "text" : "password"}
          required={required}
          minLength={minLength}
          autoComplete={autoComplete}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="w-full pr-10 pl-3.5 py-2.5 bg-[#F3F8FA] border border-slate-300 rounded-xl text-sm text-[#172B36] focus:bg-white focus:border-[#087E8B] transition-colors"
        />
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? "Hide password" : "Show password"}
          className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1.5 text-[#647782] hover:text-[#172B36] rounded-lg"
        >
          {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>
    </FormField>
  );
}
