import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ErrorBoundary from './components/common/ErrorBoundary';
import ProtectedRoute from './components/common/ProtectedRoute';
import AppLayout from './components/layout/AppLayout';

import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';
import DashboardPage from './pages/dashboard/DashboardPage';
import ResourceListPage from './pages/resources/ResourceListPage';
import ResourceDetailPage from './pages/resources/ResourceDetailPage';
import ResourceUploadPage from './pages/resources/ResourceUploadPage';
import SearchPage from './pages/search/SearchPage';
import CategoriesPage from './pages/categories/CategoriesPage';
import TagsPage from './pages/tags/TagsPage';
import AdminLogsPage from './pages/admin/AdminLogsPage';
import RecycleBinPage from './pages/admin/RecycleBinPage';
import NotFoundPage from './pages/NotFoundPage';

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <AuthProvider>
          <Routes>
            {/* 公开路由 */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* 受保护路由 */}
            <Route
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route
                path="/"
                element={
                  <ProtectedRoute requireAdmin>
                    <DashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/resources" element={<ResourceListPage />} />
              <Route path="/resources/:id" element={<ResourceDetailPage />} />
              <Route path="/upload" element={<ResourceUploadPage />} />
              <Route path="/search" element={<SearchPage />} />
              <Route
                path="/categories"
                element={
                  <ProtectedRoute requireAdmin>
                    <CategoriesPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/tags"
                element={
                  <ProtectedRoute requireAdmin>
                    <TagsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/logs"
                element={
                  <ProtectedRoute requiredPermission="admin:logs">
                    <AdminLogsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/recycle-bin"
                element={
                  <ProtectedRoute requiredPermission="admin:recycle">
                    <RecycleBinPage />
                  </ProtectedRoute>
                }
              />
            </Route>

            {/* 404 */}
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
