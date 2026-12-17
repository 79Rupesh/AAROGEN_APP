// The list is descriptive. Retrieving a version always requires a fresh authorized request.
type Summary = {lifecycle?: string; version?: number; status?: string; report_id?: string};
export function reportVersion(row:Summary) {
  const state=row.lifecycle;
  const prefix=row.version ? 'V'+row.version+' · ' : '';
  const text=state==='SUPERSEDED'?'Superseded. See the current report.':
    state==='WITHDRAWN'?'Withdrawn. Contact the laboratory.':
    state==='ON_HOLD'?'On hold. Contact the laboratory.':
    state==='CURRENT' ? ((row.version||1)>1?'Corrected report · Current':'Current report') :
    state ? 'Report unavailable' : 'Issued report';
  return {text:prefix+text,blocked:Boolean((state && !['CURRENT','SUPERSEDED'].includes(state)) ||
    (row.status && !['FINAL','AMENDED'].includes(row.status)))};
}

export function checkBundle(id:string,raw:unknown){
  const data=raw as Summary & Record<string,unknown>;
  if(data.report_id!==id || reportVersion(data).blocked || data.signer_key_status==='REVOKED')
    throw new Error('Report unavailable. Refresh the authorized history.');
  const meta=data.issuance as Record<string,unknown>|undefined;
  if(!meta && !String(data.metadata_payload).startsWith('aarogen-report:v2:'))return;
  const p=String(data.metadata_payload).split(':');
  if(!meta || !data.tenant_id || !data.order_id || meta.id!==id || data.signer_key_status!=='ACTIVE' ||
    typeof meta.number!=='number' || meta.number<2 || meta.number!==data.report_version ||
    !p[4] || (data.patient_public_key && data.patient_public_key!==p[4]) ||
    data.metadata_payload!==['aarogen-report','v2',data.tenant_id,data.order_id,p[4],data.content_sha256,
      id,meta.number,meta.source,meta.key,meta.site,meta.challenge,meta.issued,meta.context].join(':')){
    throw new Error('Signed report version mismatch.');
  }
}
