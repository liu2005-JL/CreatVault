import { Link } from 'react-router-dom';
import { FileQuestion } from 'lucide-react';

export default function NotFoundPage() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gray-50">
      <FileQuestion size={64} className="text-gray-300 mb-4" />
      <h1 className="text-4xl font-bold text-gray-400 mb-2">404</h1>
      <p className="text-gray-500 mb-6">页面不存在</p>
      <Link
        to="/"
        className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition text-sm"
      >
        返回首页
      </Link>
    </div>
  );
}
