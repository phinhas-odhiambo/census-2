"use client";

import {Sidebar} from "./Sidebar";
import {Topbar} from "./Topbar";
import {User} from "../../types/user";

export function DashboardFrame({
  children,
  title,
  subtitle
}:{
  children:React.ReactNode;
  title:string;
  subtitle:string
}){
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
            <div>
              <div className="eyebrow">National census programme · operational view</div>
              <h1 className="title">{title}</h1>
              <p className="subtitle">{subtitle}</p>
            </div>
            <div className="date-pill">23 August 2026 · Nairobi time</div>
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
