import { useState, useEffect } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
} from 'recharts';
import { analyticsApi } from '../../api/client';
import type { UploadTrend, HotResource, UserActivity, StorageSummary } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

export default function DashboardPage() {
  const [trends, setTrends] = useState<UploadTrend[]>([]);
  const [hotResources, setHotResources] = useState<HotResource[]>([]);
  const [userActivity, setUserActivity] = useState<UserActivity[]>([]);
  const [storage, setStorage] = useState<StorageSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      analyticsApi.uploadTrends({ start_date: '', end_date: '', granularity: 'day' }),
      analyticsApi.hotResources({ limit: 10 }),
      analyticsApi.userActivity({ top_n: 10 }),
      analyticsApi.storageSummary(),
    ])
      .then(([t, h, u, s]) => {
        // 后端返回直接数组，axios data 即数组
        setTrends(Array.isArray(t.data) ? t.data : []);
        setHotResources(Array.isArray(h.data) ? h.data : []);
        setUserActivity(Array.isArray(u.data) ? u.data : []);
        setStorage(s.data && typeof s.data === 'object' ? s.data : null);
      })
      .catch((err: unknown) => {
        console.error('Dashboard API error:', err);
        setError('数据分析加载失败，请刷新重试');
      })
      .finally(() => setLoading(false));
  }, []);

  // 将 by_type (Record<string,number>) 转换为数组用于饼图
  const byTypeArray =
    storage?.by_type
      ? Object.entries(storage.by_type).map(([type, size]) => ({ type, size }))
      : [];

  if (loading) return <LoadingSpinner />;

  if (error) {
    return (
      <div className="text-center py-20">
        <p className="text-red-500 mb-4">{error}</p>
        <button
          onClick={() => window.location.reload()}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm"
        >
          刷新页面
        </button>
      </div>
    );
  }

  const stats = [
    { label: '资源总数', value: storage ? `${storage.resource_count}` : '0' },
    {
      label: '活跃用户',
      value: userActivity.filter((u) => u.uploads > 0).length,
    },
    {
      label: '存储使用',
      value: storage
        ? `${(storage.total_used / 1024 / 1024).toFixed(1)} MB`
        : '-',
    },
    {
      label: '存储配额',
      value: storage
        ? `${(storage.quota / 1024 / 1024).toFixed(0)} MB`
        : '-',
    },
  ];

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">仪表盘</h2>

      {/* Stats Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-6">
        {stats.map(({ label, value }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-100 p-5">
            <p className="text-sm text-gray-500">{label}</p>
            <p className="text-2xl font-bold mt-1 text-gray-800">{value}</p>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Upload Trends */}
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">上传趋势</h3>
          {trends.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="count"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-center py-12 text-gray-400">暂无数据</p>
          )}
        </div>

        {/* Hot Resources */}
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">热度排行</h3>
          {hotResources.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={hotResources.slice(0, 8)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis
                  dataKey="original_name"
                  type="category"
                  tick={{ fontSize: 11 }}
                  width={100}
                />
                <Tooltip />
                <Bar dataKey="downloads" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-center py-12 text-gray-400">暂无数据</p>
          )}
        </div>

        {/* User Activity */}
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">用户活跃度</h3>
          {userActivity.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={userActivity.slice(0, 8)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="username" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="uploads" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-center py-12 text-gray-400">暂无数据</p>
          )}
        </div>

        {/* Storage by Type */}
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-4">存储分布</h3>
          {byTypeArray.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={byTypeArray}
                  dataKey="size"
                  nameKey="type"
                  cx="50%"
                  cy="50%"
                  outerRadius={90}
                  label={({ type, percent }) =>
                    `${type} ${(percent * 100).toFixed(0)}%`
                  }
                >
                  {byTypeArray.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-center py-12 text-gray-400">暂无数据</p>
          )}
        </div>
      </div>
    </div>
  );
}
