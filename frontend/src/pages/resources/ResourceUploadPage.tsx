import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, X, FileText, CheckCircle } from 'lucide-react';
import { resourcesApi } from '../../api/client';

export default function ResourceUploadPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<{ current: number; total: number }>({
    current: 0,
    total: 0,
  });
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = useCallback((newFiles: FileList | null) => {
    if (!newFiles) return;
    setFiles((prev) => [...prev, ...Array.from(newFiles)]);
  }, []);

  const removeFile = (i: number) => {
    setFiles((prev) => prev.filter((_, idx) => idx !== i));
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    handleFiles(e.dataTransfer.files);
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setProgress({ current: 0, total: files.length });

    if (files.length === 1) {
      const fd = new FormData();
      fd.append('file', files[0]);
      await resourcesApi.upload(fd);
    } else {
      for (const file of files) {
        const fd = new FormData();
        fd.append('files', file);
        await resourcesApi.uploadBatch(fd);
        setProgress((p) => ({ ...p, current: p.current + 1 }));
      }
    }

    setUploading(false);
    navigate('/resources');
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">上传资源</h2>

      {/* Drop Zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-2xl p-12 text-center transition ${
          dragOver
            ? 'border-primary-400 bg-primary-50'
            : 'border-gray-200 bg-white'
        }`}
      >
        <Upload
          size={48}
          className={`mx-auto mb-4 ${
            dragOver ? 'text-primary-500' : 'text-gray-300'
          }`}
        />
        <p className="text-gray-500 mb-2">
          拖拽文件到这里，或点击下方按钮选择文件
        </p>
        <label className="inline-block px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 cursor-pointer transition text-sm font-medium">
          选择文件
          <input
            type="file"
            multiple
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />
        </label>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="mt-6 bg-white rounded-xl border border-gray-100 p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">
            待上传文件 ({files.length})
          </h3>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {files.map((f, i) => (
              <div
                key={i}
                className="flex items-center gap-3 px-3 py-2 bg-gray-50 rounded-lg"
              >
                <FileText size={16} className="text-gray-400 shrink-0" />
                <span className="text-sm text-gray-700 flex-1 truncate">
                  {f.name}
                </span>
                <span className="text-xs text-gray-400">
                  {(f.size / 1024 / 1024).toFixed(1)} MB
                </span>
                {!uploading && (
                  <button
                    onClick={() => removeFile(i)}
                    className="p-1 text-gray-400 hover:text-red-500 transition"
                  >
                    <X size={14} />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="flex justify-end mt-4 gap-3">
            <button
              onClick={() => setFiles([])}
              className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800 transition"
            >
              清空
            </button>
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="flex items-center gap-2 px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition text-sm font-medium"
            >
              {uploading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  上传中... ({progress.current}/{progress.total})
                </>
              ) : (
                <>
                  <CheckCircle size={16} />
                  开始上传
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
