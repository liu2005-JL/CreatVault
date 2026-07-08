/* ---------- 通用 ---------- */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

/* ---------- 用户 ---------- */
export interface User {
  id: number;
  username: string;
  email: string;
  nickname: string | null;
  avatar_url: string | null;
  role_id: number;
  role_name: 'admin' | 'member' | 'viewer' | null;
  is_active: boolean;
  storage_used: number;
  created_at: string;
}

/* ---------- 认证 ---------- */
export interface LoginRequest {
  login: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

/* ---------- 资源 ---------- */
export interface Resource {
  id: number;
  filename: string;
  original_name: string;
  mime_type: string;
  size: number;
  width: number | null;
  height: number | null;
  duration: number | null;
  title: string | null;
  description: string | null;
  uploader_id: number;
  uploader_name: string | null;
  category_id: number | null;
  project_id: number | null;
  is_public: boolean;
  tags: string[];
  comment_count: number;
  created_at: string;
  updated_at: string;
}

export interface ResourceListOut {
  id: number;
  filename: string;
  original_name: string;
  mime_type: string;
  size: number;
  title: string | null;
  uploader_name: string | null;
  category_id: number | null;
  tags: string[];
  created_at: string;
}

export interface ShareLinkResponse {
  share_url: string;
  token: string;
  expires_at: string;
}

export interface Comment {
  id: number;
  resource_id: number;
  user_id: number;
  username: string | null;
  content: string;
  created_at: string;
}

/* ---------- 分类 ---------- */
export interface Category {
  id: number;
  name: string;
  parent_id: number | null;
  children?: Category[];
  resource_count?: number;
}

/* ---------- 标签 ---------- */
export interface Tag {
  id: number;
  name: string;
}

/* ---------- 数据分析 ---------- */
export interface UploadTrend {
  date: string;
  count: number;
  total_size: number;
}

export interface HotResource {
  resource_id: number;
  original_name: string;
  mime_type: string;
  views: number;
  downloads: number;
  comments: number;
}

export interface UserActivity {
  user_id: number;
  username: string;
  uploads: number;
  comments: number;
  last_active: string;
}

export interface StorageSummary {
  total_used: number;
  quota: number;
  resource_count: number;
  by_type: Record<string, number>;
}

/* ---------- 系统管理 ---------- */
export interface ActivityLog {
  id: number;
  user_id: number;
  username: string | null;
  action: string;
  resource_id: number | null;
  details: string | null;
  ip_address: string | null;
  created_at: string;
}

export interface RecycleBinItem {
  id: number;
  original_name: string;
  mime_type: string;
  size: number;
  uploader_name: string | null;
  deleted_at: string;
}
