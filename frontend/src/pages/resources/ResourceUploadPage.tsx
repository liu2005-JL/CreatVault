import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, X, FileText, CheckCircle, AlertCircle, Plus } from 'lucide-react';
import { resourcesApi, categoriesApi, tagsApi } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import type { AxiosError } from 'axios';

export default function ResourceUploadPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [dragOver, setDragOver] = useState(false);

  // 分类 & 标签
  const [categories, setCategories] = useState<{ id: number; name: string }[]>([]);
  const [allTags, setAllTags] = useState<{ id: number; name: string }[]>([]);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [newCategoryName, setNewCategoryName] = useState('');
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [newTagInput, setNewTagInput] = useState('');
  const [tagSearch, setTagSearch] = useState('');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');

  useEffect(() => {
    categoriesApi.list().then(({ data }) => setCategories(data));
    tagsApi.list().then(({ data }) => setAllTags(data.items ?? []));
  }, []);

  const handleFiles = useCallback((newFiles: FileList | null) => {
    if (!newFiles) return;
    setFiles((prev) => [...prev, ...Array.from(newFiles)]);
    setError('');
  }, []);

  const removeFile = (i: number) => {
    setFiles((prev) => prev.filter((_, idx) => idx !== i));
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    handleFiles(e.dataTransfer.files);
  };

  const addCustomTag = () => {
    const name = newTagInput.trim().toLowerCase();
    if (name && !selectedTags.includes(name)) {
      setSelectedTags((prev) => [...prev, name]);
    }
    setNewTagInput('');
  };

  const toggleTag = (name: string) => {
    setSelectedTags((prev) =>
      prev.includes(name) ? prev.filter((t) => t !== name) : [...prev, name]
    );
  };

  const filteredTags = allTags.filter(
    (t) =>
      (tagSearch ? t.name.includes(tagSearch.toLowerCase()) : true) &&
      !selectedTags.includes(t.name)
  );

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setError('');

    try {
      const fd = new FormData();

      // 附加分类和标签
      if (selectedCategory && selectedCategory !== '__new__') {
        fd.append('category_id', selectedCategory);
      } else if (selectedCategory === '__new__' && newCategoryName.trim()) {
        // 创建自定义分类
        try {
          const catRes = await categoriesApi.create({ name: newCategoryName.trim() });
          fd.append('category_id', String(catRes.data.id));
        } catch {
          setError('创建分类失败');
          setUploading(false);
          return;
        }
      }
      if (selectedTags.length > 0) {
        fd.append('tags', selectedTags.join(','));
      }
      if (title.trim()) fd.append('title', title.trim());
      if (description.trim()) fd.append('description', description.trim());

      if (files.length === 1) {
        fd.append('file', files[0]);
        await resourcesApi.upload(fd);
      } else {
        for (const file of files) {
          fd.append('files', file);
        }
        await resourcesApi.uploadBatch(fd);
      }

      navigate('/resources');
    } catch (err: unknown) {
      const axiosErr = err as AxiosError<{ detail?: string | Array<{ msg: string }> }>;
      let msg = '上传失败，请重试';
      const detail = axiosErr.response?.data?.detail;
      if (typeof detail === 'string') {
        msg = detail;
      } else if (Array.isArray(detail)) {
        msg = detail.map((d) => d.msg).join('; ');
      } else if (err instanceof Error) {
        msg = err.message;
      }
      setError(msg);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">上传资源</h2>

      {/* Error */}
      {error && (
        <div className="mb-4 flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          <AlertCircle size={16} />
          <span>{error}</span>
          <button
            onClick={() => setError('')}
            className="ml-auto text-red-400 hover:text-red-600"
          >
            <X size={14} />
          </button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* 左侧：元数据 */}
        <div className="lg:col-span-1 space-y-4">
          <div className="bg-white rounded-xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4">资源信息</h3>

            {/* 标题 */}
            <div className="mb-4">
              <label className="block text-xs font-medium text-gray-500 mb-1">标题（可选）</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="留空则使用文件名"
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>

            {/* 描述 */}
            <div className="mb-4">
              <label className="block text-xs font-medium text-gray-500 mb-1">描述（可选）</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="资源描述..."
                rows={3}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 resize-none"
              />
            </div>

            {/* 分类 */}
            <div className="mb-4">
              <label className="block text-xs font-medium text-gray-500 mb-1">分类</label>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 bg-white"
              >
                <option value="">不分类</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
                {user?.role_name === 'admin' && <option value="__new__">+ 新建分类</option>}
              </select>
              {selectedCategory === '__new__' && (
                <div className="flex gap-2 mt-2">
                  <input
                    type="text"
                    value={newCategoryName}
                    onChange={(e) => setNewCategoryName(e.target.value)}
                    placeholder="输入新分类名"
                    className="flex-1 px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              )}
            </div>

            {/* 标签 */}
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">标签</label>

              {/* 已选标签 */}
              {selectedTags.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mb-2">
                  {selectedTags.map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 px-2.5 py-0.5 bg-primary-100 text-primary-700 text-xs rounded-full"
                    >
                      {t}
                      <button
                        onClick={() => toggleTag(t)}
                        className="text-primary-500 hover:text-red-500"
                      >
                        <X size={12} />
                      </button>
                    </span>
                  ))}
                </div>
              )}

              {/* 搜索已有标签 */}
              <input
                type="text"
                value={tagSearch}
                onChange={(e) => setTagSearch(e.target.value)}
                placeholder="搜索已有标签..."
                className="w-full px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 mb-1"
              />

              {/* 搜索结果 */}
              {tagSearch && filteredTags.length > 0 && (
                <div className="border border-gray-100 rounded-lg max-h-32 overflow-y-auto mb-1">
                  {filteredTags.map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => { toggleTag(t.name); setTagSearch(''); }}
                      className="w-full text-left px-3 py-1.5 text-sm text-gray-600 hover:bg-primary-50"
                    >
                      {t.name}
                    </button>
                  ))}
                </div>
              )}

              {/* 自定义标签输入 */}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={newTagInput}
                  onChange={(e) => setNewTagInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addCustomTag())}
                  placeholder="输入自定义标签..."
                  className="flex-1 px-3 py-1.5 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500"
                />
                <button
                  type="button"
                  onClick={addCustomTag}
                  disabled={!newTagInput.trim()}
                  className="px-3 py-1.5 bg-gray-100 text-gray-600 rounded-lg text-sm hover:bg-gray-200 disabled:opacity-50"
                >
                  <Plus size={14} />
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* 右侧：文件上传区 */}
        <div className="lg:col-span-2">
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

          {/* 文件列表 */}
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
                    <span className="text-sm text-gray-700 flex-1 truncate">{f.name}</span>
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
                  onClick={() => {
                    setFiles([]);
                    setSelectedCategory('');
                    setSelectedTags([]);
                  }}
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
                      上传中...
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
      </div>
    </div>
  );
}
