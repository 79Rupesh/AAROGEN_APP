import React from "react";
import {
  LayoutDashboard,
  IdCard,
  FileText,
  History,
  Stethoscope,
  ShieldCheck,
  Users,
  Bell,
  CircleHelp,
  Settings,
  LogOut,
  UserRound,
  BadgeCheck,
  ClipboardCheck,
  TestTube,
  ClipboardList,
  FlaskConical,
  Barcode,
  FileChartColumn,
  UserCog,
  Microscope,
  Package,
  Truck,
  Receipt,
  ChartNoAxesCombined,
  ScrollText,
  FileCheck,
  FileSignature,
  AlertTriangle,
  PackageCheck,
  ScanLine,
  Monitor,
  FileInput,
  UserPlus,
  Search,
  ClipboardPlus,
  CalendarDays,
  CreditCard,
  Printer,
  ShoppingCart,
  Building2,
  ShieldAlert,
  Headset,
  Home,
  KeyRound,
  Info,
  BriefcaseMedical,
  Mail,
} from "lucide-react";

export type AppIconName =
  | "dashboard"
  | "home"
  | "idCard"
  | "fileText"
  | "history"
  | "stethoscope"
  | "shieldCheck"
  | "users"
  | "bell"
  | "help"
  | "settings"
  | "logout"
  | "userRound"
  | "badgeCheck"
  | "clipboardCheck"
  | "testTube"
  | "clipboardList"
  | "flask"
  | "barcode"
  | "fileChart"
  | "userCog"
  | "microscope"
  | "package"
  | "truck"
  | "receipt"
  | "analytics"
  | "scrollText"
  | "fileCheck"
  | "fileSignature"
  | "alertTriangle"
  | "packageCheck"
  | "scanLine"
  | "monitor"
  | "fileInput"
  | "userPlus"
  | "search"
  | "clipboardPlus"
  | "calendar"
  | "creditCard"
  | "printer"
  | "shoppingCart"
  | "building"
  | "shieldAlert"
  | "headset"
  | "key"
  | "info"
  | "services"
  | "mail";

export function AppIcon({
  name,
  size = "sidebar",
  className = "",
}: {
  name: AppIconName;
  size?: "sidebar" | "button" | "feature";
  className?: string;
}) {
  const sizeClass =
    size === "feature"
      ? "w-6 h-6 shrink-0"
      : size === "button"
      ? "w-4 h-4 shrink-0"
      : "w-[18px] h-[18px] shrink-0";
  const cls = `${sizeClass} ${className}`.trim();

  switch (name) {
    case "dashboard": return <LayoutDashboard className={cls} />;
    case "home": return <Home className={cls} />;
    case "idCard": return <IdCard className={cls} />;
    case "fileText": return <FileText className={cls} />;
    case "history": return <History className={cls} />;
    case "stethoscope": return <Stethoscope className={cls} />;
    case "shieldCheck": return <ShieldCheck className={cls} />;
    case "users": return <Users className={cls} />;
    case "bell": return <Bell className={cls} />;
    case "help": return <CircleHelp className={cls} />;
    case "settings": return <Settings className={cls} />;
    case "logout": return <LogOut className={cls} />;
    case "userRound": return <UserRound className={cls} />;
    case "badgeCheck": return <BadgeCheck className={cls} />;
    case "clipboardCheck": return <ClipboardCheck className={cls} />;
    case "testTube": return <TestTube className={cls} />;
    case "clipboardList": return <ClipboardList className={cls} />;
    case "flask": return <FlaskConical className={cls} />;
    case "barcode": return <Barcode className={cls} />;
    case "fileChart": return <FileChartColumn className={cls} />;
    case "userCog": return <UserCog className={cls} />;
    case "microscope": return <Microscope className={cls} />;
    case "package": return <Package className={cls} />;
    case "truck": return <Truck className={cls} />;
    case "receipt": return <Receipt className={cls} />;
    case "analytics": return <ChartNoAxesCombined className={cls} />;
    case "scrollText": return <ScrollText className={cls} />;
    case "fileCheck": return <FileCheck className={cls} />;
    case "fileSignature": return <FileSignature className={cls} />;
    case "alertTriangle": return <AlertTriangle className={cls} />;
    case "packageCheck": return <PackageCheck className={cls} />;
    case "scanLine": return <ScanLine className={cls} />;
    case "monitor": return <Monitor className={cls} />;
    case "fileInput": return <FileInput className={cls} />;
    case "userPlus": return <UserPlus className={cls} />;
    case "search": return <Search className={cls} />;
    case "clipboardPlus": return <ClipboardPlus className={cls} />;
    case "calendar": return <CalendarDays className={cls} />;
    case "creditCard": return <CreditCard className={cls} />;
    case "printer": return <Printer className={cls} />;
    case "shoppingCart": return <ShoppingCart className={cls} />;
    case "building": return <Building2 className={cls} />;
    case "shieldAlert": return <ShieldAlert className={cls} />;
    case "headset": return <Headset className={cls} />;
    case "key": return <KeyRound className={cls} />;
    case "info": return <Info className={cls} />;
    case "services": return <BriefcaseMedical className={cls} />;
    case "mail": return <Mail className={cls} />;
  }
}
