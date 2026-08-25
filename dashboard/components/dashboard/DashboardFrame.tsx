"use client";

import {Sidebar} from "./Sidebar";
import {Topbar} from "./Topbar";
import {User} from "../../types/user";
import {useEffect,useState} from "react";

export function DashboardFrame({
  children,
  title,
  subtitle
}:{
  children:React.ReactNode;
  title:React.ReactNode;
  subtitle:string
}){
  const [nairobiDate,setNairobiDate]=useState<string|null>(null);
  const visualTitle=typeof title!=="string";
  useEffect(()=>{
    const updateDate=()=>setNairobiDate(new Intl.DateTimeFormat("en-GB",{timeZone:"Africa/Nairobi",day:"numeric",month:"long",year:"numeric"}).format(new Date()));
    updateDate();
    const interval=window.setInterval(updateDate,60000);
    return ()=>window.clearInterval(interval);
  },[]);
  const user:User={
    id:"demo-admin",
    phone:"",
    role:"admin",
    created_at:"",
    updated_at:"",
    last_login_at:null
  };

  return (
    <div className="shell">
      <Sidebar/>
      <div className="main">
        <Topbar user={user}/>
        <main className="content">
          <div className="title-row">
            {visualTitle ? <div className="title-visual-row"><div className="title-visual">{title}</div><div className="title-copy"><div className="eyebrow">National census programme · operational view</div><p className="subtitle">{subtitle}</p></div></div> : <div><div className="eyebrow">National census programme · operational view</div><h1 className="title">{title}</h1><p className="subtitle">{subtitle}</p></div>}
            <div className="date-pill">{nairobiDate ? `${nairobiDate} · Nairobi time` : "\u00a0"}</div>
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
