import {api,ApiEnvelope} from "../lib/api";
import {OverviewStats,PopulationStats,QualityStats,ActivityStats,SyncStats,GeoJSONResponse,Paginated} from "../types/dashboard";
import {Household} from "../types/household";
export const getOverview=()=>api.get<ApiEnvelope<OverviewStats>>("/api/dashboard/overview/");
export const getPopulation=()=>api.get<ApiEnvelope<PopulationStats>>("/api/dashboard/population/");
export const getQuality=()=>api.get<ApiEnvelope<QualityStats>>("/api/dashboard/data-quality/");
export const getActivity=()=>api.get<ApiEnvelope<ActivityStats>>("/api/dashboard/activity/");
export const getSync=()=>api.get<ApiEnvelope<SyncStats>>("/api/dashboard/sync/");
export const getGeography=(params?:{bbox?:string;limit?:number})=>api.get<GeoJSONResponse>("/api/dashboard/geography/households/",{params});
export async function downloadExport(kind:"households"|"population"){const response=await api.get<Blob>(`/api/dashboard/exports/${kind}/`,{responseType:"blob"});const disposition=response.headers["content-disposition"]||"";const match=disposition.match(/filename="?([^";]+)"?/i);const url=URL.createObjectURL(response.data);const link=document.createElement("a");link.href=url;link.download=match?.[1]||`hesabu-${kind}.csv`;document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);}
export async function getHouseholds(params:{page?:number;page_size?:number;search?:string;status?:string;date_from?:string;date_to?:string;ordering?:string}){return api.get<Paginated<Household>>("/api/dashboard/households/",{params});}
