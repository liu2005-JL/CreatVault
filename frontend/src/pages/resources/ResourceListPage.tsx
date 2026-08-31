import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  Upload,
  FileText,
  Image as ImageIcon,
  Video,
  Music,
  Play,
  Search,
  X,
} from 'lucide-react';
import { searchApi, tagsApi } from '../../api/client';
import type { ResourceListOut } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import ProtectedImage from '../../components/common/ProtectedImage';

const typeIcon = (mime: string) => {
  if (mime.startsWith('image/')) return ImageIcon;
  if (mime.startsWith('video/')) return Video;
  if (mime.startsWith('audio/')) return Music;
  return FileText;
};

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

// 类型筛选项：与搜索页保持一致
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

export default function ResourceListPage() {
  const [resources, setResources] = useState<ResourceListOut[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  // 筛选条件
  const [q, setQ] = useState('');
  const [mimeType, setMimeType] = useState('');
  const [selectedTag, setSelectedTag] = useState('');
  const [allTags, setAllTags] = useState<{ id: number; name: string }[]>([]);

  const pageSize = 20;

  useEffect(() => {
    tagsApi
      .list({ page_size: 200 })
      .then(({ data }) => setAllTags(data.items ?? []))
      .catch(() => {});
  }, []);

  const fetchList = useCallback(() => {
    setLoading(true);
    // 复用搜索接口（无筛选时返回全部未删除资源）
    const params: Record<string, string | number> = { page, page_size: pageSize };
    if (q.trim()) params.q = q.trim();
    if (mimeType) params.mime_type = mimeType;
    if (selectedTag) params.tags = selectedTag;
    searchApi
      .search(params)
      .then(({ data }) => {
        setResources(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  }, [page, q, mimeType, selectedTag]);

  useEffect(() => {
    fetchList();
  }, [fetchList]);

  const hasFilter = Boolean(q.trim() || mimeType || selectedTag);

  const clearFilters = () => {
    setQ('');
    setMimeType('');
    setSelectedTag('');
    setPage(1);
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">资源库</h2>
          <p className="text-gray-500 text-sm mt-1">
            共 {total} 个资源{hasFilter ? '（已筛选）' : ''}
          </p>
        </div>
        <Link
          to="/upload"
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm font-medium"
        >
          <Upload size={16} />
          上传资源
        </Link>
      </div>

      {/* 筛选栏：关键词 + 类型 + 标签 */}
      <div className="bg-white rounded-xl border border-gray-100 p-3 mb-6 space-y-3">
        <div className="flex gap-2">
          <input
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
            onKeyDown={(e) => e.key === 'Enter' && setPage(1)}
            placeholder="搜索名称、类型（如 png、mp4）..."
            className="flex-1 px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
          <button
            onClick={() => setPage(1)}
            className="flex items-center gap-1.5 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm"
          >
            <Search size={15} /> 筛选
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {TYPE_OPTIONS.map((opt) => {
            const all = opt.value === '';
            const active = !all && mimeType === opt.value;
            return (
              <button
                key={opt.label}
                onClick={() => {
                  setMimeType(all ? '' : opt.value);
                  setPage(1);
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

          <select
            value={selectedTag}
            onChange={(e) => {
              setSelectedTag(e.target.value);
              setPage(1);
            }}
            className="ml-auto px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none bg-white"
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
              <X size={14} /> 清空
            </button>
          )}
        </div>
      </div>

      {resources.length === 0 ? (
        <div className="text-center py-20 text-gray-400">
          <Upload size={48} className="mx-auto mb-4 opacity-50" />
          <p>{hasFilter ? '没有符合条件的资源' : '暂未上传任何资源'}</p>
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {resources.map((r) => {
              const Icon = typeIcon(r.mime_type);
              return (
                <Link
                  key={r.id}
                  to={`/resources/${r.id}`}
                  className="bg-white rounded-xl border border-gray-100 p-4 hover:shadow-md hover:border-primary-200 transition group"
                >
                  <div className="w-full aspect-video bg-gray-100 rounded-lg flex items-center justify-center mb-3 overflow-hidden">
                    {r.mime_type.startsWith('image/') ? (
                      <ProtectedImage
                        resourceId={r.id}
                        alt={r.original_name}
                        className="w-full h-full object-cover"
                      />
                    ) : r.mime_type.startsWith('video/') ? (
                      <div className="w-full h-full bg-gray-900 flex items-center justify-center relative group-hover:bg-gray-800 transition">
                        <div className="w-10 h-10 rounded-full bg-white/20 flex items-center justify-center group-hover:bg-white/30 group-hover:scale-110 transition">
                          <Play size={18} className="text-white ml-0.5" />
                        </div>
                      </div>
                    ) : (
                      <Icon size={32} className="text-gray-400" />
                    )}
                  </div>
                  <p className="text-sm font-medium text-gray-800 truncate group-hover:text-primary-600 transition">
                    {r.title || r.original_name}
                  </p>
                  <div className="flex items-center justify-between mt-1.5 text-xs text-gray-400">
                    <span>{formatSize(r.size)}</span>
                    <span>{r.uploader_name ?? ''}</span>
                  </div>
                  {r.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-1">
                      {r.tags.slice(0, 3).map((t) => (
                        <span
                          key={t}
                          className="px-1.5 py-0.5 bg-primary-50 text-primary-600 text-[10px] rounded"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}
                </Link>
              );
            })}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-center gap-2 mt-8">
            {Array.from({ length: Math.ceil(total / pageSize) }, (_, i) => (
              <button
                key={i}
                onClick={() => setPage(i + 1)}
                className={`w-9 h-9 rounded-lg text-sm font-medium transition ${
                  page === i + 1
                    ? 'bg-primary-600 text-white'
                    : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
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
