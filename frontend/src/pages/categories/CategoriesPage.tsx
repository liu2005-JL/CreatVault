import { useState, useEffect } from 'react';
import { FolderTree, Plus, Pencil, Trash2, ChevronDown } from 'lucide-react';
import { categoriesApi } from '../../api/client';
import type { Category } from '../../types';
import LoadingSpinner from '../../components/common/LoadingSpinner';

function CategoryRow({
  cat,
  depth = 0,
  onEdit,
  onDelete,
}: {
  cat: Category;
  depth?: number;
  onEdit: (c: Category) => void;
  onDelete: (id: number) => void;
}) {
  return (
    <>
      <div
        className="flex items-center gap-3 px-3 py-2 hover:bg-gray-50 rounded-lg group"
        style={{ paddingLeft: `${12 + depth * 24}px` }}
      >
        <FolderTree size={16} className="text-primary-400 shrink-0" />
        <span className="flex-1 text-sm text-gray-700">{cat.name}</span>
        <div className="hidden group-hover:flex items-center gap-1">
          <button
            onClick={() => onEdit(cat)}
            className="p-1 text-gray-400 hover:text-primary-600 transition"
          >
            <Pencil size={14} />
          </button>
          <button
            onClick={() => onDelete(cat.id)}
            className="p-1 text-gray-400 hover:text-red-500 transition"
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>
      {cat.children?.map((child) => (
        <CategoryRow
          key={child.id}
          cat={child}
          depth={depth + 1}
          onEdit={onEdit}
          onDelete={onDelete}
        />
      ))}
    </>
  );
}

export default function CategoriesPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);
  const [newName, setNewName] = useState('');
  const [editing, setEditing] = useState<Category | null>(null);
  const [editName, setEditName] = useState('');

  const fetch = () => {
    categoriesApi.list().then(({ data }) => {
      setCategories(data);
      setLoading(false);
    });
  };

  useEffect(() => { fetch(); }, []);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    await categoriesApi.create({ name: newName.trim() });
    setNewName('');
    setAdding(false);
    fetch();
  };

  const handleEdit = async () => {
    if (!editing || !editName.trim()) return;
    await categoriesApi.update(editing.id, editName.trim());
    setEditing(null);
    fetch();
  };

  const handleDelete = async (id: number) => {
    if (!confirm('确定要删除此分类吗？')) return;
    try {
      await categoriesApi.delete(id);
      fetch();
    } catch {
      alert('删除失败：分类可能包含子分类或关联了资源');
    }
  };

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">分类管理</h2>
        <button
          onClick={() => setAdding(true)}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm font-medium"
        >
          <Plus size={16} /> 新建分类
        </button>
      </div>

      {/* Add Form */}
      {adding && (
        <div className="flex gap-3 mb-4 bg-white rounded-xl border border-primary-200 p-4">
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
            placeholder="分类名称"
            autoFocus
            className="flex-1 px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500"
          />
          <button
            onClick={handleCreate}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm hover:bg-primary-700"
          >
            确认
          </button>
          <button
            onClick={() => setAdding(false)}
            className="px-4 py-2 text-gray-500 text-sm"
          >
            取消
          </button>
        </div>
      )}

      {/* Edit Dialog */}
      {editing && (
  <div className="fixed inset-0 bg-black/30 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-96 shadow-xl">
            <h3 className="font-semibold mb-4">重命名分类</h3>
            <input
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleEdit()}
              autoFocus
              className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm outline-none focus:ring-2 focus:ring-primary-500 mb-4"
            />
            <div className="flex gap-2 justify-end">
              <button
                onClick={() => setEditing(null)}
                className="px-4 py-2 text-sm text-gray-500"
              >
                取消
              </button>
              <button
                onClick={handleEdit}
                className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm hover:bg-primary-700"
              >
                保存
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tree */}
      <div className="bg-white rounded-xl border border-gray-100 p-2">
        {categories.length === 0 ? (
          <p className="text-center py-12 text-gray-400">暂无分类</p>
        ) : (
          categories.map((cat) => (
            <CategoryRow
              key={cat.id}
              cat={cat}
              onEdit={(c) => {
                setEditing(c);
                setEditName(c.name);
              }}
              onDelete={handleDelete}
            />
          ))
        )}
      </div>
    </div>
  );
}
