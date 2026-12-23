import { expect, it, vi, afterEach } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { PatientTimelinePage } from "@/pages/patient/PatientTimelinePage";
import { PatientDocumentsPage } from "@/pages/patient/PatientDocumentsPage";
import { LabReportCard } from "@/components/phr/LabReportCard";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";

const actor = vi.hoisted(() => ({ id:"test-account", global_patient_id:"test-subject" }));
vi.mock("@/lib/auth/AuthContext", () => ({useAuth:()=>({user:actor})}));
afterEach(() => { vi.unstubAllGlobals(); });

it("does not display records from a mismatched PHR subject", async () => {
  vi.stubGlobal("fetch",async (path:string)=>Response.json(path.endsWith("/timeline") ? {
    patient_id:"another-subject", count:1, items:[{record_id:"other",title:"TEST ONLY wrong patient"}],
  } : []));
  render(<PatientTimelinePage/>);
  expect(await screen.findByText(/could not load/i)).toBeVisible();
  expect(screen.queryByText("TEST ONLY wrong patient")).toBeNull();
});

it("requires explicit verification metadata on a report card", () => {
  const {rerender} = render(<LabReportCard report={{id:"r1"}}/>);
  expect(screen.queryByText("Verified")).toBeNull();
  rerender(<LabReportCard report={{id:"r1",verification_status:"VERIFIED"}}/>);
  expect(screen.getByText("Verified")).toBeVisible();
});

it("keeps the grant in the request header and rejects an unexpected viewer type", async () => {
  const request = vi.fn(async (path:string, init: RequestInit) => {
    if (path.endsWith("/download-authorization")) return Response.json({token:"TEST-ONLY-GRANT"});
    expect(new Headers(init.headers).get("X-Document-Token")).toBe("TEST-ONLY-GRANT");
    return new Response("TEST ONLY",{headers:{"content-type":"text/html"}});
  });
  vi.stubGlobal("fetch",request);
  render(<SecureDocumentViewerModal patientId="test-subject" documentId="fixture" title="TEST ONLY" onClose={()=>{}}/>);
  expect(await screen.findByText(/Unsupported secure document type/i)).toBeVisible();
  expect(request.mock.calls.map(([url])=>url)).toEqual([
    "/phr/patients/test-subject/documents/fixture/download-authorization",
    "/phr/patients/test-subject/documents/fixture/download",
  ]);
  expect(document.querySelector("iframe")).toBeNull();
});

it("uses the patient subject and decodes a PHR timeline envelope", async () => {
  const request = vi.fn(async (path:string) => Response.json(path.endsWith("/timeline") ? {
    patient_id:"test-subject", count:1, items:[
      {record_id:"q1", title:"TEST ONLY history", date:"2026-01-03", category:"LAB_REPORT", verification_status:"PENDING"},
    ],
  } : []));
  vi.stubGlobal("fetch",request);
  render(<PatientTimelinePage />);
  expect(await screen.findByText("TEST ONLY history")).toBeVisible();
  expect(request.mock.calls.map(([path])=>path)).toContain("/phr/patients/test-subject/timeline");
});

it("does not infer verification or invent an event date from missing metadata", async () => {
  vi.stubGlobal("fetch", async (path:string) => Response.json(path.endsWith("/reports")
    ? [{report_id:"r1",title:"TEST ONLY incomplete"}] : []));
  render(<PatientTimelinePage />);
  expect(await screen.findByText("TEST ONLY incomplete")).toBeVisible();
  expect(screen.queryByText("Verified")).toBeNull();
  expect(screen.getByText(/date unavailable/i)).toBeVisible();
});

it("does not present unavailable records as an empty medical history", async () => {
  vi.stubGlobal("fetch",async()=>new Response("",{status:503}));
  render(<PatientTimelinePage />);
  expect(await screen.findByText(/could not load/i)).toBeVisible();
  expect(screen.queryByText("No longitudinal records yet")).toBeNull();
});

it("reloads the owner's stored documents and opens the selected document via a grant", async () => {
  const calls:string[]=[];
  vi.stubGlobal("fetch",async (path:string) => {
    calls.push(path);
    if (path.endsWith("/documents")) return Response.json([{
      document_id:"doc-01", title:"TEST ONLY file", content_type:"application/pdf",
      provenance:"PATIENT_UPLOADED", verification_status:"UNVERIFIED", scan_status:"CLEAN",
    }]);
    return new Response("",{status:403});
  });
  render(<PatientDocumentsPage/>);
  fireEvent.click(await screen.findByRole("button",{name:"View TEST ONLY file"}));
  expect(await screen.findByText(/Access denied/i)).toBeVisible();
  expect(calls).toEqual(["/phr/patients/test-subject/documents",
    "/phr/patients/test-subject/documents/doc-01/download-authorization"]);
});

it("posts JSON with the subject, a retry key and maps the vault document ID", async () => {
  const sent:RequestInit[]=[];
  const paths:string[]=[];
  vi.stubGlobal("fetch",async (path:string,init:RequestInit)=>{
    if (path.endsWith("/documents")) return Response.json([]);
    paths.push(path);
    sent.push(init);
    return sent.length===1 ? new Response("",{status:503}) :
      Response.json({document_id:"doc-01", verification_status:"UNVERIFIED"},{status:201});
  });
  render(<PatientDocumentsPage/>);
  fireEvent.change(screen.getByLabelText(/Select File/i), {
    target:{files:[new File(["TEST ONLY"],"fixture.pdf",{type:"application/pdf"})]},
  });
  const button=screen.getByRole("button",{name:/Upload Document/i});
  fireEvent.click(button);
  await screen.findByText(/unavailable|failed/i);
  fireEvent.click(button);
  expect(await screen.findByText(/Document uploaded to VAULT-002/i)).toBeVisible();
  expect(screen.getByText("fixture.pdf")).toBeVisible();
  expect(paths).toEqual(Array(2).fill("/phr/patients/test-subject/documents/upload"));
  const keys=sent.map(x=>new Headers(x.headers).get("Idempotency-Key"));
  expect(keys[0]).toBeTruthy();
  expect(keys[1]).toEqual(keys[0]);
  expect(JSON.parse(String(sent[1].body))).toMatchObject({file_base64:btoa("TEST ONLY"),content_type:"application/pdf"});
});
