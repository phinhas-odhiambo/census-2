export type UserRole = "admin" | "enumerator";
export interface User {id:string;phone:string;firebase_uid?:string|null;role:UserRole;created_at:string;last_login_at?:string|null;updated_at:string}
