import {api,ApiEnvelope} from "../lib/api"; import {Household,HouseholdMember} from "../types/household";
export async function listHouseholds(){return api.get<ApiEnvelope<Household[]>>("/api/v1/households/");}
export async function getHousehold(id:string){return api.get<ApiEnvelope<Household>>(`/api/v1/households/${id}/`);}
export async function listMembers(id:string){return api.get<ApiEnvelope<HouseholdMember[]>>(`/api/v1/households/${id}/members/`);}
