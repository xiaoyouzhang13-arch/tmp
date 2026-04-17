from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CustomUserViewSet, PostViewSet, CommentViewSet, CategoryViewSet, TagViewSet,
    ForumViewSet, TopicViewSet, ForumPostViewSet, PaperGridPostView, LoginView, FileViewSet, APIKeyViewSet
)
from .papergrid_bridge import (
    papergrid_public_posts,
    papergrid_public_post_detail,
    papergrid_comments_list_or_create,
    papergrid_comments_recent,
    papergrid_admin_comments_list,
    papergrid_admin_comment_detail,
    papergrid_auth_login,
)

router = DefaultRouter()
router.register(r'users', CustomUserViewSet)
router.register(r'posts', PostViewSet)
router.register(r'comments', CommentViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'tags', TagViewSet)
router.register(r'forums', ForumViewSet)
router.register(r'topics', TopicViewSet)
router.register(r'forum-posts', ForumPostViewSet, basename='forum-post')

urlpatterns = [
    path('', include(router.urls)),
    # PaperGrid前端API路由
    path('plugin/posts/', PaperGridPostView.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/posts/<int:pk>/', PaperGridPostView.as_view({'get': 'retrieve', 'patch': 'update', 'delete': 'destroy'})),
    # 分类和标签API路由
    path('plugin/categories/', CategoryViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/categories/<int:pk>/', CategoryViewSet.as_view({'get': 'retrieve', 'patch': 'update', 'delete': 'destroy'})),
    path('plugin/tags/', TagViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/tags/<int:pk>/', TagViewSet.as_view({'get': 'retrieve', 'patch': 'update', 'delete': 'destroy'})),
    # 评论API路由
    path('plugin/comments/', CommentViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/comments/<int:pk>/', CommentViewSet.as_view({'get': 'retrieve', 'patch': 'update', 'delete': 'destroy'})),
    # 用户API路由
    path('plugin/users/', CustomUserViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/users/<int:pk>/', CustomUserViewSet.as_view({'get': 'retrieve', 'patch': 'update', 'delete': 'destroy'})),
    # 登录API路由
    path('plugin/login/', LoginView.as_view()),
    # 文件管理API路由
    path('plugin/files/', FileViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/files/<int:pk>/', FileViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'})),
    # API密钥管理API路由
    path('plugin/api-keys/', APIKeyViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('plugin/api-keys/<int:pk>/', APIKeyViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'})),

    # PaperGrid 展示桥接接口（由 Next 服务端调用）
    path('papergrid/public/posts/', papergrid_public_posts, name='papergrid_public_posts'),
    path('papergrid/public/posts/<slug:slug>/', papergrid_public_post_detail, name='papergrid_public_post_detail'),
    path('papergrid/comments/', papergrid_comments_list_or_create, name='papergrid_comments_list_or_create'),
    path('papergrid/comments/recent/', papergrid_comments_recent, name='papergrid_comments_recent'),
    path('papergrid/admin/comments/', papergrid_admin_comments_list, name='papergrid_admin_comments_list'),
    path('papergrid/admin/comments/<int:comment_id>/', papergrid_admin_comment_detail, name='papergrid_admin_comment_detail'),

    # PaperGrid 登录适配（使用 Django 已注册账号）
    path('papergrid/auth/login/', papergrid_auth_login, name='papergrid_auth_login'),
]
