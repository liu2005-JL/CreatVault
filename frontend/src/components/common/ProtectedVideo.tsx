import { useState, useEffect, useRef } from 'react';
import { Loader2, AlertCircle } from 'lucide-react';
import { resourcesApi } from '../../api/client';

interface Props {
  resourceId: number;
  className?: string;
  /** 'video' | 'audio' — 默认 'video' */
  mediaType?: 'video' | 'audio';
}

/**
 * 视频/音频播放组件
 *
 * 直接使用 <video>/<audio> 标签加载后端绝对 URL（绕过 Vite 代理），
 * 配合后端 CORS 头和 Accept-Ranges 支持 Range 请求，实现流式播放。
 */
export default function ProtectedVideo({ resourceId, className, mediaType = 'video' }: Props) {
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [error, setError] = useState(false);
  const [videoReady, setVideoReady] = useState(false);
  const mediaRef = useRef<HTMLVideoElement | HTMLAudioElement>(null);

  useEffect(() => {
    let cancelled = false;
    resourcesApi
      .getDownloadUrl(resourceId)
      .then(({ data }) => {
        if (!cancelled && data.download_url) {
          setDownloadUrl(data.download_url);
        }
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [resourceId]);

  const handleLoadedMetadata = () => setVideoReady(true);
  const handleMediaError = () => setError(true);

  // 错误状态
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center bg-gray-900/80 text-gray-400 gap-2">
        <AlertCircle size={24} />
        <span className="text-sm">媒体加载失败</span>
        {downloadUrl && (
          <button
            onClick={() => window.open(downloadUrl, '_blank')}
            className="text-xs text-blue-400 hover:text-blue-300 underline mt-1"
          >
            在新标签页中打开
          </button>
        )}
      </div>
    );
  }

  // 获取 URL 中
  if (!downloadUrl) {
    return (
      <div className="flex items-center justify-center bg-gray-900/80 text-gray-400">
        <Loader2 size={24} className="animate-spin" />
      </div>
    );
  }

  // 视频就绪前显示加载状态
  const showLoading = !videoReady;

  if (mediaType === 'audio') {
    return (
      <div className={`relative ${className || ''}`}>
        {showLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900/80 z-10">
            <Loader2 size={20} className="animate-spin text-gray-400" />
          </div>
        )}
        <audio
          ref={mediaRef as React.RefObject<HTMLAudioElement>}
          src={downloadUrl}
          controls
          preload="metadata"
          crossOrigin="anonymous"
          onLoadedMetadata={handleLoadedMetadata}
          onError={handleMediaError}
          className="w-full"
        />
      </div>
    );
  }

  return (
    <div className={`relative bg-black ${className || ''}`}>
      {/* 加载遮罩 */}
      {showLoading && (
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-gray-900 z-10 gap-3">
          <Loader2 size={28} className="animate-spin text-gray-400" />
          <span className="text-gray-500 text-xs">加载中...</span>
        </div>
      )}

      {/* 视频标签 */}
      <video
        ref={mediaRef as React.RefObject<HTMLVideoElement>}
        src={downloadUrl}
        controls
        preload="metadata"
        crossOrigin="anonymous"
        playsInline
        onLoadedMetadata={handleLoadedMetadata}
        onError={handleMediaError}
        className="w-full h-full"
        style={{ display: videoReady ? 'block' : 'block' }}
      />
    </div>
  );
}
