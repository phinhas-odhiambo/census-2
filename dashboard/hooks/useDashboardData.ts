"use client";
import {useQuery} from "@tanstack/react-query";import {getActivity,getGeography,getOverview,getPopulation,getQuality,getSync} from "../services/dashboard";
export const useOverview=()=>useQuery({queryKey:["dashboard","overview"],queryFn:getOverview,refetchInterval:60000});
export const usePopulation=()=>useQuery({queryKey:["dashboard","population"],queryFn:getPopulation});
export const useQuality=()=>useQuery({queryKey:["dashboard","quality"],queryFn:getQuality});
export const useActivity=()=>useQuery({queryKey:["dashboard","activity"],queryFn:getActivity});
export const useSync=()=>useQuery({queryKey:["dashboard","sync"],queryFn:getSync});
export const useGeography=(params?:{bbox?:string;limit?:number})=>useQuery({queryKey:["dashboard","geography",params],queryFn:()=>getGeography(params)});
