import { Button, Card, Form, Input, message, Modal, Select, Space, Switch, Table, Tag, Typography } from "antd";
import { useEffect, useState } from "react";
import { createAdmin, listAdmins, setAdminStatus, type AdminItem } from "../api/admins";
import { extractErrorMessage } from "../api/errors";
import { useAuthStore } from "../store/authStore";

export default function AdminsPage(){
 const [rows,setRows]=useState<AdminItem[]>([]); const [open,setOpen]=useState(false); const [loading,setLoading]=useState(false); const [form]=Form.useForm(); const current=useAuthStore(s=>s.admin);
 const load=async()=>{setLoading(true);try{setRows(await listAdmins())}catch(e){message.error(extractErrorMessage(e))}finally{setLoading(false)}};
 useEffect(()=>{void load()},[]);
 const submit=async()=>{try{const values=await form.validateFields();await createAdmin(values);message.success("Đã tạo tài khoản; bắt buộc đổi mật khẩu lần đầu");setOpen(false);form.resetFields();await load()}catch(e){if(!(e as {errorFields?:unknown}).errorFields)message.error(extractErrorMessage(e))}};
 return <Space direction="vertical" size={20} style={{width:"100%"}}><Space style={{justifyContent:"space-between",width:"100%"}}><div><Typography.Title level={2} style={{margin:0}}>Quản trị viên</Typography.Title><Typography.Text type="secondary">Tài khoản mới phải đổi mật khẩu ở lần sử dụng đầu.</Typography.Text></div><Button type="primary" onClick={()=>setOpen(true)}>Thêm quản trị viên</Button></Space><Card><Table rowKey="admin_id" dataSource={rows} loading={loading} columns={[
  {title:"Username",dataIndex:"username"},{title:"Họ tên",dataIndex:"full_name"},{title:"Vai trò",dataIndex:"role",render:v=><Tag>{v}</Tag>},{title:"Hoạt động",dataIndex:"is_active",render:(v:boolean,r:AdminItem)=><Switch checked={v} disabled={r.admin_id===current?.admin_id} onChange={async checked=>{try{await setAdminStatus(r.admin_id,checked);await load()}catch(e){message.error(extractErrorMessage(e))}}}/>} ]}/></Card>
 <Modal title="Tạo quản trị viên" open={open} onCancel={()=>setOpen(false)} onOk={()=>void submit()}><Form form={form} layout="vertical" initialValues={{role:"staff"}}><Form.Item name="username" label="Username" rules={[{required:true}]}><Input/></Form.Item><Form.Item name="full_name" label="Họ tên" rules={[{required:true}]}><Input/></Form.Item><Form.Item name="email" label="Email" rules={[{required:true,type:"email"}]}><Input/></Form.Item><Form.Item name="password" label="Mật khẩu tạm" rules={[{required:true,min:8}]}><Input.Password/></Form.Item><Form.Item name="role" label="Vai trò"><Select options={[{value:"staff",label:"Staff"},{value:"super_admin",label:"Super Admin"}]}/></Form.Item></Form></Modal></Space>
}
