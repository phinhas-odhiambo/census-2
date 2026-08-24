"use client";
import {DashboardFrame} from "../../../components/dashboard/DashboardFrame";
import {ApiState} from "../../../components/dashboard/ApiState";
import {useActivity} from "../../../hooks/useDashboardData";

export default function SystemActivity(){const query=useActivity();const d=query.data?.data.data;return <DashboardFrame title="System activity" subtitle="Available user and submission activity aggregates from the dashboard API"><ApiState loading={query.isLoading} error={query.isError} empty={Boolean(d&&!Object.keys(d).length)}>{d&&<div className="metric-grid">{Object.entries(d).map(([key,value])=><div className="card metric" key={key}><span>{key.replaceAll("_"," ")}</span><strong>{String(value)}</strong></div>)}</div>}</ApiState><div className="callout">Detailed audit events, synchronization events and error logs are not exposed by the current backend contract.</div></DashboardFrame>}
