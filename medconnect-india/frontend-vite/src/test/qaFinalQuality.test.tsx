import { afterEach, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QualityPolicies } from "@/pages/lab/QualityPolicies";

afterEach(() => vi.unstubAllGlobals());

it("distinguishes denied QC evidence from empty results and ignores old branch replies",async()=>{
  let finish!: (value:Response)=>void;
  const past=new Promise<Response>(resolve=>{finish=resolve;});
  vi.stubGlobal("fetch",async (path:string)=>{
    const url=new URL(path,location.origin);
    const branch=url.searchParams.get("site");
    if (url.pathname.endsWith("/policies")) return Response.json([]);
    if (!branch) return new Response("",{status:403});
    if (url.pathname.endsWith("/analyzer-bindings")) {
      if (branch==="first") return past;
      return Response.json([{site:branch,serial:"TEST ONLY current"}]);
    }
    return Response.json([]);
  });
  render(<QualityPolicies lab="test-lab"/>);
  expect(await screen.findByText(/QC decisions unavailable/i)).toBeVisible();
  expect(screen.getByText(/Analyzer bindings unavailable/i)).toBeVisible();
  expect(screen.queryByText(/No QC evaluation decisions/i)).toBeNull();
  const field=screen.getByLabelText(/Branch UUID \(/i);
  fireEvent.change(field,{target:{value:"first"}});
  fireEvent.change(field,{target:{value:"second"}});
  expect(await screen.findByText("TEST ONLY current")).toBeVisible();
  expect(screen.getByText(/No QC evaluation decisions/i)).toBeVisible();
  finish(Response.json([{site:"first",serial:"TEST ONLY stale"}]));
  await new Promise(resolve=>setTimeout(resolve,0));
  expect(screen.queryByText("TEST ONLY stale")).toBeNull();
  expect(screen.getByText("TEST ONLY current")).toBeVisible();
});
