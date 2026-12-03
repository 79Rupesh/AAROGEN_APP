export interface PrintingConnectedOrganization {
  id: string;
  name: string;
  code: string;
  city?: string | null;
  is_active: boolean;
}

export const PRINTING_SERVICE_CATEGORIES = [
  "Medical Report Printing",
  "Laboratory Report Printing",
  "Barcode Labels",
  "Laboratory Stationery",
  "Document Printing",
  "Document Binding",
  "Healthcare Forms",
  "Other Configured Services",
] as const;

export type PrintingServiceCategory = (typeof PRINTING_SERVICE_CATEGORIES)[number];

export const PRINT_JOB_LIFECYCLE = [
  "Request Received",
  "Accepted",
  "Printing Queued",
  "Printing in Progress",
  "Quality Check",
  "Completed",
  "Dispatched",
  "Delivered",
] as const;
