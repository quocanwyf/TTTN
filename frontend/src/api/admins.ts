import { apiClient } from "./client";
export interface AdminItem { admin_id:number; username:string; full_name:string; role:"super_admin"|"staff"; is_active:boolean; must_change_password?:boolean }
export const listAdmins = () => apiClient.get<{data:AdminItem[]}>("/admins").then(r=>r.data.data);
export const createAdmin = (payload:{username:string;password:string;email:string;full_name:string;role:string}) => apiClient.post("/admins",payload).then(r=>r.data);
export const setAdminStatus = (id:number,is_active:boolean) => apiClient.patch(`/admins/${id}/status`,{is_active}).then(r=>r.data);
