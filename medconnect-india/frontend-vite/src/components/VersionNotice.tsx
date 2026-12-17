import { recalled, type Publication } from "@/lib/reportLifecycle";
export function VersionNotice({item}:{item:Publication}) {
  if(!item.lifecycle)return null;
  if(recalled(item))return <p role="alert" className="font-semibold text-red-800">
    {item.lifecycle==="WITHDRAWN"?"Withdrawn":"Report on hold"} · Do not use. Contact the laboratory.</p>;
  return <p className="font-semibold text-slate-800">V{item.version} · {item.lifecycle==="SUPERSEDED"?
    "Superseded · Historical copy only. See V"+item.latest_version:item.status==="AMENDED"?"Corrected · Current version":"Current version"}</p>;
}
