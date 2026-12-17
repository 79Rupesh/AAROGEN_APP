export type Publication = {version?:number; lifecycle?:string; latest_version?:number; status?:string};
export function recalled(item:Publication) {
  return !!item.lifecycle && !["CURRENT","SUPERSEDED"].includes(item.lifecycle);
}
