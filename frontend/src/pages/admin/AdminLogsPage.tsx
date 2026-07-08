import { useState, useEffect } from 'react';
import { adminApi } from '../../api/client';
import type { ActivityLog } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';

export default function AdminLogsPage() {
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');

  const fetch = () => {
    setLoading(true);
    const params: Record<string, string | number> = { page, page_size: 30 };
    if (filter) params.action = filter;
    adminApi
      .logs(params)
      .then(({ data }) => {
        setLogs(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetch();
  }, [page, filter]);

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">操作日志</h2>

      <div className="flex gap-3 mb-4">
        <select
          value={filter}
          onChange={(e) => {
            setFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none"
        >
          <option value="">全部操作</option>
          <option value="upload">上传</option>
          <option value="download">下载</option>
          <option value="delete">删除</option>
          <option value="login">登录</option>
        </select>
      </div>

      <div className="bg-white rounded-xl border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-left">
              <th className="px-4 py-3 font-medium text-gray-500">时间</th>
              <th className="px-4 py-3 font-medium text-gray-500">用户</th>
              <th className="px-4 py-3 font-medium text-gray-500">操作</th>
              <th className="px-4 py-3 font-medium text-gray-500">资源ID</th>
              <th className="px-4 py-3 font-medium text-gray-500">详情</th>
              <th className="px-4 py-3 font-medium text-gray-500">IP</th>
            </tr>
          </thead>
          <tbody>
            {logs.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-12 text-gray-400">
                  暂无日志
                </td>
              </tr>
            ) : (
              logs.map((l) => (
                <tr key={l.id} className="border-t border-gray-50 hover:bg-gray-50">
                  <td className="px-4 py-3 text-gray-600">
                    {new Date(l.created_at).toLocaleString('zh-CN')}
                  </td>
                  <td className="px-4 py-3 text-gray-700">
                    {l.user?.username ?? `#${l.user_id}`}
                  </td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 bg-primary-50 text-primary-600 rounded text-xs">
                      {l.action}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-500">
                    {l.resource_id ?? '-'}
                  </td>
                  <td className="px-4 py-3 text-gray-500 max-w-xs truncate">
                    {l.details ?? '-'}
                  </td>
                  <td className="px-4 py-3 text-gray-400 text-xs">
                    {l.ip_address ?? '-'}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-center gap-2 mt-4">
        {Array.from({ length: Math.ceil(total / 30) }, (_, i) => (
          <button
            key={i}
            onClick={() => setPage(i + 1)}
            className={`w-8 h-8 rounded-lg text-sm ${
              page === i + 1
                ? 'bg-primary-600 text-white'
                : 'bg-white border border-gray-200 text-gray-600'
            }`}
          >
            {i + 1}
          </button>
        ))}
      </div>
    </div>
  );
}
