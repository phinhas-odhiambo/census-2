"use client";
import {useQuery} from "@tanstack/react-query";
import {DashboardFrame} from "../../../components/dashboard/DashboardFrame";
import {ApiState} from "../../../components/dashboard/ApiState";
import {getHouseholds} from "../../../services/dashboard";

export default function LiveMonitoring(){
 const query=useQuery({queryKey:["dashboard","live-monitoring"],queryFn:()=>getHouseholds({page:1,page_size:25,ordering:"-updated_at"})});
 const data=query.data?.data;
 return <DashboardFrame title="Live monitoring" subtitle="Latest household records from the dashboard API · refresh manually to check for updates">
  <div className="toolbar card"><span>Last checked: {query.data?new Date().toLocaleTimeString():"—"}</span><button className="secondary" onClick={()=>query.refetch()} disabled={query.isFetching}>{query.isFetching?"Refreshing…":"Refresh"}</button></div>
  <section className="card table-card"><ApiState loading={query.isLoading} error={query.isError} empty={Boolean(data&&!data.results.length)}><div className="table-scroll"><table><thead><tr><th>Household</th><th>Status</th><th>Enumerator ID</th><th>Submitted</th><th>Updated</th></tr></thead><tbody>{data?.results.map(h=><tr key={h.id}><td><strong>{h.household_code}</strong><small>{h.id}</small></td><td><span className="badge">{h.submission_status}</span></td><td>{h.user_id}</td><td>{h.submitted_at?new Date(h.submitted_at).toLocaleString():"Not submitted"}</td><td>{new Date(h.updated_at).toLocaleString()}</td></tr>)}</tbody></table></div></ApiState></section>
 </DashboardFrame>
}
