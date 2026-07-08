import { useState, useEffect } from 'react';
import { Tags, Plus, Pencil, Trash2 } from 'lucide-react';
import { tagsApi } from '../../api/client';
import type { Tag } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';

export default function TagsPage() {
  const [tags, setTags] = useState<Tag[]>([]);
  const [loading, setLoading] = useState(true);
  const [newName, setNewName] = useState('');
  const [editing, setEditing] = useState<Tag | null>(null);
  const [editName, setEditName] = useState('');

  const fetch = () => tagsApi.list().then(({ data }) => {
    setTags(data.items ?? []);
    setLoading(false);
  });

  useEffect(() => { fetch(); }, []);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    await tagsApi.create(newName.trim());
    setNewName('');
    fetch();
  };

  const handleEdit = async () => {
    if (!editing || !editName.trim()) return;
    await tagsApi.update(editing.id, editName.trim());
    setEditing(null);
    fetch();
  };

  const handleDelete = async (id: number) => {
    if (!confirm('确定要删除此标签吗？')) return;
    await tagsApi.delete(id);
    fetch();
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">标签管理</h2>
      </div>

      <div className="flex gap-3 mb-6">
        <input
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
          placeholder="输入新标签名称..."
          className="flex-1 px-4 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500"
        />
        <button
          onClick={handleCreate}
          disabled={!newName.trim()}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition text-sm font-medium"
        >
          <Plus size={16} /> 添加
        </button>
      </div>

      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-96 shadow-xl">
            <h3 className="font-semibold mb-4">修改标签</h3>
            <input
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleEdit()}
              autoFocus
              className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 mb-4"
            />
            <div className="flex gap-2 justify-end">
              <button onClick={() => setEditing(null)} className="px-4 py-2 text-sm text-gray-500">取消</button>
              <button onClick={handleEdit} className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm hover:bg-primary-700">保存</button>
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-3">
        {tags.length === 0 ? (
          <p className="text-center w-full py-12 text-gray-400">暂无标签</p>
        ) : (
          tags.map((t) => (
            <div
              key={t.id}
              className="flex items-center gap-2 px-3 py-1.5 bg-white border border-gray-100 rounded-full group hover:border-primary-200 transition shadow-sm"
            >
              <Tags size={14} className="text-primary-400" />
              <span className="text-sm text-gray-700">{t.name}</span>
              <button
                onClick={() => {
                  setEditing(t);
                  setEditName(t.name);
                }}
                className="p-0.5 text-gray-400 hover:text-primary-600 transition opacity-0 group-hover:opacity-100"
              >
                <Pencil size={12} />
              </button>
              <button
                onClick={() => handleDelete(t.id)}
                className="p-0.5 text-gray-400 hover:text-red-500 transition opacity-0 group-hover:opacity-100"
              >
                <Trash2 size={12} />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
