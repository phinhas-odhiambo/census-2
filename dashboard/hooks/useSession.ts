"use client";

import {useEffect,useState} from "react";
import {User} from "../types/user";

const developmentUser:User={
  id:"demo-admin",
  phone:"",
  role:"admin",
  created_at:"",
  updated_at:"",
  last_login_at:null
};

const developmentAuthEnabled=process.env.NEXT_PUBLIC_DASHBOARD_DEV_AUTH==="true";

export function useSession(){
  const [user]=useState<User|null>(developmentAuthEnabled?developmentUser:null);
  const [loading,setLoading]=useState(false);

  useEffect(()=>{
    setLoading(false);
  },[]);

  return {user,loading};
}
