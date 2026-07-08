import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FolderOpen,
  Search,
  Tags,
  FolderTree,
  Settings,
  Trash2,
  LogOut,
  Upload,
  User,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const commonItems = [
  { to: '/resources', icon: FolderOpen, label: '资源库' },
  { to: '/upload', icon: Upload, label: '上传' },
  { to: '/search', icon: Search, label: '搜索' },
];

const adminOnlyItems = [
  { to: '/', icon: LayoutDashboard, label: '仪表盘' },
  { to: '/categories', icon: FolderTree, label: '分类' },
  { to: '/tags', icon: Tags, label: '标签' },
];

const adminPanelItems = [
  { to: '/admin/logs', icon: Settings, label: '操作日志' },
  { to: '/admin/recycle-bin', icon: Trash2, label: '回收站' },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isAdmin = user?.role_name === 'admin';

  return (
    <aside className="w-64 bg-white border-r border-gray-200 flex flex-col h-screen sticky top-0">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-gray-100">
        <h1 className="text-xl font-bold text-primary-600">CreatVault</h1>
        <p className="text-xs text-gray-400 mt-0.5">创意资源协作平台</p>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {isAdmin && (
          <>
            <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1">
              数据看板
            </p>
            {adminOnlyItems.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`
                }
              >
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </>
        )}

        <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1 mt-2">
          资源
        </p>
        {commonItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}

        {isAdmin && (
          <>
            <div className="pt-4 pb-1">
              <p className="px-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">
                系统管理
              </p>
            </div>
            {adminPanelItems.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`
                }
              >
                <Icon size={18} />
                {label}
              </NavLink>
            ))}
          </>
        )}
      </nav>

      {/* User */}
      <div className="border-t border-gray-100 px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
            <User size={16} className="text-primary-600" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-700 truncate">
              {user?.username ?? '用户'}
            </p>
            <p className="text-xs text-gray-400">
            {user?.role_name === 'admin'
              ? '管理员'
              : user?.role_name === 'viewer'
                ? '只读访客'
                : '成员'}
          </p>
          </div>
          <button
            onClick={handleLogout}
            className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
            title="退出登录"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
}
