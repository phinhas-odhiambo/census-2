import axios from "axios";

export const api = axios.create({baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000", headers:{"Content-Type":"application/json"}});
api.interceptors.request.use((config)=>{if(typeof window !== "undefined"){const demoMode=process.env.NEXT_PUBLIC_DASHBOARD_DEV_AUTH==="true";let token=demoMode?process.env.NEXT_PUBLIC_DASHBOARD_DEMO_TOKEN||"":sessionStorage.getItem("hesabu_access");if(demoMode&&!token)token=sessionStorage.getItem("hesabu_access")||localStorage.getItem("demoAccess")||"";if(token) config.headers.Authorization=`Bearer ${token}`;}return config;});
api.interceptors.response.use((r)=>r,(error)=>{if(error.response?.status===401 && typeof window !== "undefined"){sessionStorage.removeItem("hesabu_access");sessionStorage.removeItem("hesabu_user");window.location.href="/login";}return Promise.reject(error);});

export interface ApiEnvelope<T>{status:string;data:T;message?:string}
