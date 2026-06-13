"use client";

interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

interface UserTableProps {
  users: User[];
  onRoleChange: (userId: string, newRole: string) => void;
  loading?: boolean;
}

const ROLE_LABELS: Record<string, { label: string; color: string }> = {
  admin: { label: "Admin", color: "bg-purple-100 text-purple-700 border-purple-200" },
  school_admin: { label: "School Admin", color: "bg-blue-100 text-blue-700 border-blue-200" },
  teacher: { label: "Teacher", color: "bg-emerald-100 text-emerald-700 border-emerald-200" },
  viewer: { label: "Viewer", color: "bg-gray-100 text-gray-700 border-gray-200" },
};

export function UserTable({ users, onRoleChange, loading = false }: UserTableProps) {
  if (loading) {
    return (
      <div className="py-8 text-center text-gray-400">
        <div className="animate-spin inline-block w-6 h-6 border-2 border-indigo-500 border-t-transparent rounded-full mb-2" />
        <p className="text-sm">กำลังโหลด...</p>
      </div>
    );
  }

  if (users.length === 0) {
    return (
      <div className="py-8 text-center text-gray-400 text-sm">
        ไม่พบข้อมูลผู้ใช้
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-200">
            <th className="text-left p-3 font-medium text-gray-500">ชื่อ</th>
            <th className="text-left p-3 font-medium text-gray-500">Email</th>
            <th className="text-left p-3 font-medium text-gray-500">Role</th>
            <th className="text-left p-3 font-medium text-gray-500">สถานะ</th>
            <th className="text-left p-3 font-medium text-gray-500">Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((user) => {
            const roleInfo = ROLE_LABELS[user.role] || { label: user.role, color: "bg-gray-100 text-gray-700" };
            return (
              <tr key={user.id} className="border-b border-gray-100 hover:bg-gray-50 transition-colors">
                <td className="p-3">
                  <div className="font-medium text-gray-800">{user.full_name}</div>
                  <div className="text-xs text-gray-400">@{user.username}</div>
                </td>
                <td className="p-3 text-gray-600">{user.email}</td>
                <td className="p-3">
                  <select
                    value={user.role}
                    onChange={(e) => {
                      if (window.confirm(`ต้องการเปลี่ยน role ของ ${user.full_name} เป็น ${ROLE_LABELS[e.target.value]?.label || e.target.value}?`)) {
                        onRoleChange(user.id, e.target.value);
                      }
                    }}
                    className="border border-gray-200 rounded-lg px-2 py-1.5 text-xs focus:ring-2 focus:ring-indigo-300 outline-none bg-white"
                  >
                    <option value="admin">Admin</option>
                    <option value="school_admin">School Admin</option>
                    <option value="teacher">Teacher</option>
                    <option value="viewer">Viewer</option>
                  </select>
                </td>
                <td className="p-3">
                  <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${roleInfo.color}`}>
                    {roleInfo.label}
                  </span>
                </td>
                <td className="p-3">
                  <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${user.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                    {user.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
