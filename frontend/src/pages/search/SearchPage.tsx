import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Search, Image as ImageIcon, Video, Music, FileText, X } from 'lucide-react';
import { searchApi, tagsApi } from '../../api/client';
import type { ResourceListOut } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import ProtectedImage from '../../components/common/ProtectedImage';

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

// 类型筛选项：value 传给后端 mime_type（支持 /* 前缀与逗号列表）
const TYPE_OPTIONS = [
  { label: '全部类型', value: '', icon: null },
  { label: '图片', value: 'image/*', icon: ImageIcon },
  { label: '视频', value: 'video/*', icon: Video },
  { label: '音频', value: 'audio/*', icon: Music },
  { label: 'PDF', value: 'application/pdf', icon: FileText },
  {
    label: '压缩包',
    value: 'application/zip,application/x-zip-compressed,application/x-rar-compressed',
    icon: FileText,
  },
];

export default function SearchPage() {
  const [q, setQ] = useState('');
  const [mimeType, setMimeType] = useState('');
  const [selectedTag, setSelectedTag] = useState('');
  const [allTags, setAllTags] = useState<{ id: number; name: string }[]>([]);
  const [results, setResults] = useState<ResourceListOut[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    tagsApi
      .list({ page_size: 200 })
      .then(({ data }) => setAllTags(data.items ?? []))
      .catch(() => {});
  }, []);

  const hasFilter = Boolean(q.trim() || mimeType || selectedTag);

  const doSearch = () => {
    if (!hasFilter) return;
    setLoading(true);
    setSearched(true);
    const params: Record<string, string | number> = { page: 1, page_size: 20 };
    if (q.trim()) params.q = q.trim();
    if (mimeType) params.mime_type = mimeType;
    if (selectedTag) params.tags = selectedTag;
    searchApi
      .search(params)
      .then(({ data }) => {
        setResults(data.items);
        setTotal(data.total);
      })
      .catch(() => {
        setResults([]);
        setTotal(0);
      })
      .finally(() => setLoading(false));
  };

  const clearFilters = () => {
    setQ('');
    setMimeType('');
    setSelectedTag('');
    setResults([]);
    setTotal(0);
    setSearched(false);
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">高级搜索</h2>

      {/* 关键词 */}
      <div className="flex gap-3 mb-4">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && doSearch()}
          placeholder="搜索文件名、标题、标签或类型（如 png、mp4）..."
          className="flex-1 px-4 py-2.5 border border-gray-200 rounded-lg outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-sm"
        />
        <button
          onClick={() => doSearch()}
          className="flex items-center gap-2 px-6 py-2.5 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm font-medium"
        >
          <Search size={16} /> 搜索
        </button>
      </div>

      {/* 类型筛选 */}
      <div className="flex flex-wrap items-center gap-2 mb-4">
        <span className="text-xs text-gray-500 mr-1">类型：</span>
        {TYPE_OPTIONS.map((opt) => {
          const all = opt.value === '';
          const active = !all && mimeType === opt.value;
          return (
            <button
              key={opt.label}
              onClick={() => {
                setMimeType(all ? '' : opt.value);
                setSearched(false);
              }}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm transition border ${
                (all && mimeType === '') || active
                  ? 'bg-primary-600 text-white border-primary-600'
                  : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
              }`}
            >
              {opt.icon && <opt.icon size={14} />}
              {opt.label}
            </button>
          );
        })}
      </div>

      {/* 标签筛选 */}
      <div className="flex flex-wrap items-center gap-2 mb-6">
        <span className="text-xs text-gray-500 mr-1">标签：</span>
        <select
          value={selectedTag}
          onChange={(e) => {
            setSelectedTag(e.target.value);
            setSearched(false);
          }}
          className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 bg-white"
        >
          <option value="">全部标签</option>
          {allTags.map((t) => (
            <option key={t.id} value={t.name}>
              {t.name}
            </option>
          ))}
        </select>
        {hasFilter && (
          <button
            onClick={clearFilters}
            className="flex items-center gap-1 px-3 py-1.5 text-xs text-gray-500 hover:text-red-500 transition"
          >
            <X size={14} /> 清空筛选
          </button>
        )}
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
                    {r.tags.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-1">
                        {r.tags.map((t) => (
                          <span
                            key={t}
                            className="px-1.5 py-0.5 bg-primary-50 text-primary-600 text-[10px] rounded"
                          >
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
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
