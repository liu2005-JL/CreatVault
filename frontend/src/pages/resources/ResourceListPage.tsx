import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Upload,
  FileText,
  Image,
  Video,
  Music,
  Play,
} from 'lucide-react';
import { resourcesApi } from '../../api/client';
import type { ResourceListOut } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import ProtectedImage from '../../components/common/ProtectedImage';

const typeIcon = (mime: string) => {
  if (mime.startsWith('image/')) return Image;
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

export default function ResourceListPage() {
  const [resources, setResources] = useState<ResourceListOut[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const pageSize = 20;

  useEffect(() => {
    setLoading(true);
    resourcesApi
      .list({ page, page_size: pageSize })
      .then(({ data }) => {
        setResources(data.items);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  }, [page]);

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">资源库</h2>
          <p className="text-gray-500 text-sm mt-1">共 {total} 个资源</p>
        </div>
        <Link
          to="/upload"
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm font-medium"
        >
          <Upload size={16} />
          上传资源
        </Link>
      </div>

      {resources.length === 0 ? (
        <div className="text-center py-20 text-gray-400">
          <Upload size={48} className="mx-auto mb-4 opacity-50" />
          <p>暂未上传任何资源</p>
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
