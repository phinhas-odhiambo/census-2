import axios from "axios";

export const api = axios.create({baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000", headers:{"Content-Type":"application/json"}});
api.interceptors.request.use((config)=>{if(typeof window !== "undefined"){let token=sessionStorage.getItem("hesabu_access");if(!token&&process.env.NEXT_PUBLIC_DASHBOARD_DEV_AUTH==="true"){token=localStorage.getItem("demoAccess")||process.env.NEXT_PUBLIC_DASHBOARD_DEMO_TOKEN||"";}if(token) config.headers.Authorization=`Bearer ${token}`;}return config;});
api.interceptors.response.use((r)=>r,(error)=>{if(error.response?.status===401 && typeof window !== "undefined"){sessionStorage.removeItem("hesabu_access");sessionStorage.removeItem("hesabu_user");window.location.href="/login";}return Promise.reject(error);});

export interface ApiEnvelope<T>{status:string;data:T;message?:string}
