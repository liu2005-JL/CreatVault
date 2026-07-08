import { useState, useEffect } from 'react';
import { Trash2, RotateCcw } from 'lucide-react';
import { adminApi } from '../../api/client';
import type { RecycleBinItem } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';

export default function RecycleBinPage() {
  const [items, setItems] = useState<RecycleBinItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetch = () => {
    setLoading(true);
    adminApi
      .recycleBin({ page, page_size: 20 })
      .then(({ data }) => {
        setItems(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetch(); }, [page]);

  const handleRestore = async (id: number) => {
    await adminApi.restore(id);
    fetch();
  };

  const handlePermanentDelete = async (id: number) => {
    if (!confirm('彻底删除后无法恢复，确定继续？')) return;
    await adminApi.permanentDelete(id);
    fetch();
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">回收站</h2>

      {items.length === 0 ? (
        <div className="text-center py-20 text-gray-400">
          <Trash2 size={48} className="mx-auto mb-4 opacity-50" />
          <p>回收站为空</p>
        </div>
      ) : (
        <>
          <div className="bg-white rounded-xl border border-gray-100 overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-gray-50 text-left">
                  <th className="px-4 py-3 font-medium text-gray-500">文件名</th>
                  <th className="px-4 py-3 font-medium text-gray-500">类型</th>
                  <th className="px-4 py-3 font-medium text-gray-500">大小</th>
                  <th className="px-4 py-3 font-medium text-gray-500">删除时间</th>
                  <th className="px-4 py-3 font-medium text-gray-500">操作</th>
                </tr>
              </thead>
              <tbody>
                {items.map((r) => (
                  <tr key={r.id} className="border-t border-gray-50 hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-700 font-medium">
                      {r.original_name}
                    </td>
                    <td className="px-4 py-3 text-gray-500">{r.mime_type}</td>
                    <td className="px-4 py-3 text-gray-500">
                      {(r.size / 1024 / 1024).toFixed(1)} MB
                    </td>
                    <td className="px-4 py-3 text-gray-500">
                      {r.deleted_at
                        ? new Date(r.deleted_at).toLocaleString('zh-CN')
                        : '-'}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleRestore(r.id)}
                          className="flex items-center gap-1 px-2.5 py-1 text-xs text-green-600 hover:bg-green-50 rounded transition"
                        >
                          <RotateCcw size={12} /> 恢复
                        </button>
                        <button
                          onClick={() => handlePermanentDelete(r.id)}
                          className="flex items-center gap-1 px-2.5 py-1 text-xs text-red-500 hover:bg-red-50 rounded transition"
                        >
                          <Trash2 size={12} /> 彻底删除
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-center gap-2 mt-4">
            {Array.from({ length: Math.ceil(total / 20) }, (_, i) => (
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
        </>
      )}
    </div>
  );
}
