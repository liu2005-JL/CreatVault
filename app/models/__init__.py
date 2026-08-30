"""数据模型包 - 确保所有模型在 Base metadata 中注册"""
from app.models.role import Role, DEFAULT_PERMISSIONS
from app.models.user import User
from app.models.category import Category
from app.models.tag import Tag
from app.models.resource import Resource
from app.models.resource_tag import ResourceTag
from app.models.comment import Comment
from app.models.activity_log import ActivityLog
from app.models.project import Project
from app.models.system_setting import SystemSetting
