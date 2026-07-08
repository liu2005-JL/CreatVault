import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

interface Props {
  children: React.ReactNode;
  requiredPermission?: string;
}

export default function ProtectedRoute({ children, requiredPermission }: Props) {
  const { isAuthenticated, isLoading, user } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="animate-spin w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (requiredPermission && user) {
    // admin 拥有所有权限，其他角色按名称核对
    const isAdmin = user.role_name === 'admin';
    if (!isAdmin) {
      return (
        <div className="flex flex-col items-center justify-center h-screen text-gray-500">
          <p className="text-6xl mb-4">403</p>
          <p className="text-lg">您没有访问此页面的权限</p>
        </div>
      );
    }
  }

  return <>{children}</>;
}
