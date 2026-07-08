import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Search } from 'lucide-react';
import { searchApi } from '../../api/client';
import type { ResourceListOut } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import ProtectedImage from '../../components/common/ProtectedImage';

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

export default function SearchPage() {
  const [q, setQ] = useState('');
  const [results, setResults] = useState<ResourceListOut[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const doSearch = () => {
    if (!q.trim()) return;
    setLoading(true);
    setSearched(true);
    searchApi
      .search({ q, page: 1, page_size: 20 })
      .then(({ data }) => {
        setResults(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">高级搜索</h2>

      <div className="flex gap-3 mb-8">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && doSearch()}
          placeholder="搜索文件名、标签、类型..."
          className="flex-1 px-4 py-2.5 border border-gray-200 rounded-lg outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-sm"
        />
        <button
          onClick={() => doSearch()}
          className="flex items-center gap-2 px-6 py-2.5 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm font-medium"
        >
          <Search size={16} /> 搜索
        </button>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : searched ? (
        <>
          <p className="text-sm text-gray-500 mb-4">找到 {total} 个结果</p>
          {results.length === 0 ? (
            <p className="text-center py-16 text-gray-400">未找到匹配的资源</p>
          ) : (
            <div className="space-y-3">
              {results.map((r) => (
                <Link
                  key={r.id}
                  to={`/resources/${r.id}`}
                  className="flex items-center gap-4 bg-white rounded-xl border border-gray-100 p-4 hover:shadow-md hover:border-primary-200 transition"
                >
                  <div className="w-12 h-12 bg-gray-100 rounded-lg flex items-center justify-center shrink-0 overflow-hidden">
                    {r.mime_type.startsWith('image/') ? (
                      <ProtectedImage
                        resourceId={r.id}
                        alt=""
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <Search size={20} className="text-gray-400" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-800 truncate">
                      {r.title || r.original_name}
                    </p>
                    <p className="text-xs text-gray-400 mt-0.5">
                      {formatSize(r.size)} · {r.mime_type} ·{' '}
                      {new Date(r.created_at).toLocaleDateString('zh-CN')}
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
