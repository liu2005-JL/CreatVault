import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Download,
  Share2,
  MessageSquare,
  Trash2,
  Image,
  Video,
  Music,
  FileText,
} from 'lucide-react';
import { resourcesApi } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import type { Resource, Comment } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import ProtectedImage from '../../components/common/ProtectedImage';
import ProtectedVideo from '../../components/common/ProtectedVideo';

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

const typeIcon = (mime: string) => {
  if (mime.startsWith('image/')) return Image;
  if (mime.startsWith('video/')) return Video;
  if (mime.startsWith('audio/')) return Music;
  return FileText;
};

export default function ResourceDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [resource, setResource] = useState<Resource | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(true);
  const [shareUrl, setShareUrl] = useState('');

  useEffect(() => {
    if (!id) return;
    Promise.all([
      resourcesApi.getById(Number(id)),
      resourcesApi.getComments(Number(id)),
    ])
      .then(([res, com]) => {
        setResource(res.data);
        // comments 返回 PaginatedResponse，items 是评论数组
        setComments(com.data.items || com.data);
      })
      .finally(() => setLoading(false));
  }, [id]);

  const handleDownload = async () => {
    if (!id) return;
    const { data } = await resourcesApi.getDownloadUrl(Number(id));
    window.open(data.download_url, '_blank');
  };

  const handleShare = async () => {
    if (!id) return;
    const { data } = await resourcesApi.share(Number(id), 24);
    // MessageResponse 返回 { message, detail }
    setShareUrl(data.detail);
    if (data.detail) navigator.clipboard.writeText(data.detail);
  };

  const handleDelete = async () => {
    if (!id || !confirm('确定要删除此资源吗？')) return;
    await resourcesApi.delete(Number(id));
    navigate('/resources');
  };

  const handleComment = async () => {
    if (!id || !newComment.trim()) return;
    const { data } = await resourcesApi.addComment(Number(id), newComment.trim());
    setComments((prev) => [data, ...prev]);
    setNewComment('');
  };

  if (loading) return <LoadingSpinner />;
  if (!resource) return <p className="text-center py-20 text-gray-400">资源不存在</p>;

  const Icon = typeIcon(resource.mime_type);

  return (
    <div>
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-1 text-gray-500 hover:text-gray-700 mb-4 text-sm"
      >
        <ArrowLeft size={16} /> 返回
      </button>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Preview */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-gray-100 overflow-hidden">
          <div className="aspect-video bg-black flex items-center justify-center overflow-hidden">
            {resource.mime_type.startsWith('image/') ? (
              <ProtectedImage
                resourceId={resource.id}
                alt={resource.original_name}
                className="max-w-full max-h-full object-contain"
              />
            ) : resource.mime_type.startsWith('video/') ? (
              <ProtectedVideo
                resourceId={resource.id}
                className="w-full h-full"
              />
            ) : resource.mime_type.startsWith('audio/') ? (
              <ProtectedVideo
                resourceId={resource.id}
                className="w-full h-14"
                mediaType="audio"
              />
            ) : (
              <Icon size={64} className="text-gray-300" />
            )}
          </div>

          <div className="p-5">
            <h2 className="text-xl font-bold text-gray-800 mb-1">
              {resource.title || resource.original_name}
            </h2>
            {resource.description && (
              <p className="text-gray-500 text-sm mt-1">{resource.description}</p>
            )}

            <div className="flex flex-wrap gap-2 mt-3">
              {resource.tags?.map((t, i) => (
                <span
                  key={i}
                  className="px-2.5 py-0.5 bg-primary-50 text-primary-600 text-xs rounded-full"
                >
                  {t}
                </span>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-4 mt-4 pt-4 border-t border-gray-100 text-sm text-gray-500">
              <span>{formatSize(resource.size)}</span>
              <span>{resource.mime_type}</span>
              {resource.width && <span>{resource.width} × {resource.height}</span>}
              <span>上传于 {new Date(resource.created_at).toLocaleDateString('zh-CN')}</span>
              <span>by {resource.uploader_name || '未知'}</span>
            </div>

            <div className="flex items-center gap-3 mt-4">
              <button
                onClick={handleDownload}
                className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm"
              >
                <Download size={16} /> 下载
              </button>
              <button
                onClick={handleShare}
                className="flex items-center gap-2 px-4 py-2 border border-gray-200 rounded-lg hover:bg-gray-50 transition text-sm"
              >
                <Share2 size={16} /> {shareUrl ? '已复制链接' : '分享'}
              </button>
              {(user?.role_name === 'admin' || user?.id === resource.uploader_id) && (
                <button
                  onClick={handleDelete}
                  className="flex items-center gap-2 px-4 py-2 text-red-500 hover:bg-red-50 rounded-lg transition text-sm ml-auto"
                >
                  <Trash2 size={16} /> 删除
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Comments */}
        <div className="bg-white rounded-xl border border-gray-100 p-5 h-fit">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-gray-700 mb-4">
            <MessageSquare size={16} />
            评论 ({comments.length})
          </h3>

          <div className="flex gap-2 mb-4">
            <input
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleComment()}
              className="flex-1 px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              placeholder="添加评论..."
            />
            <button
              onClick={handleComment}
              disabled={!newComment.trim()}
              className="px-3 py-2 bg-primary-600 text-white rounded-lg text-sm disabled:opacity-50 hover:bg-primary-700 transition"
            >
              发送
            </button>
          </div>

          <div className="space-y-3 max-h-96 overflow-y-auto">
            {comments.map((c) => (
              <div key={c.id} className="p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-medium text-gray-700">
                    {c.username ?? `用户 #${c.user_id}`}
                  </span>
                  <span className="text-xs text-gray-400">
                    {new Date(c.created_at).toLocaleString('zh-CN')}
                  </span>
                </div>
                <p className="text-sm text-gray-600">{c.content}</p>
              </div>
            ))}
            {comments.length === 0 && (
              <p className="text-center text-sm text-gray-400 py-4">
                暂无评论
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
