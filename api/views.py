from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.models import CustomUser
from blog.models import Post, Comment, Category, Tag
from forum.models import Forum, Topic, Post as ForumPost
from .serializers import (
    CustomUserSerializer, PostSerializer, CommentSerializer, CategorySerializer, TagSerializer,
    ForumSerializer, TopicSerializer, ForumPostSerializer, PaperGridPostSerializer
)


class CustomUserViewSet(viewsets.ModelViewSet):
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
    permission_classes = [IsAuthenticated]


class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.filter(is_published=True)
    serializer_class = PostSerializer
    permission_classes = [AllowAny]


class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.filter(is_approved=True)
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [AllowAny]


class ForumViewSet(viewsets.ModelViewSet):
    queryset = Forum.objects.all()
    serializer_class = ForumSerializer
    permission_classes = [AllowAny]


class TopicViewSet(viewsets.ModelViewSet):
    queryset = Topic.objects.all()
    serializer_class = TopicSerializer
    permission_classes = [AllowAny]


class ForumPostViewSet(viewsets.ModelViewSet):
    queryset = ForumPost.objects.all()
    serializer_class = ForumPostSerializer
    permission_classes = [IsAuthenticated]


class PaperGridPostView(viewsets.ModelViewSet):
    """PaperGrid前端API视图"""
    queryset = Post.objects.all()
    serializer_class = PaperGridPostSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get', 'post', 'patch', 'delete']
    
    def list(self, request, *args, **kwargs):
        """获取文章列表"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """创建文章"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    def retrieve(self, request, *args, **kwargs):
        """获取文章详情"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    def update(self, request, *args, **kwargs):
        """更新文章"""
        partial = kwargs.pop('partial', True)  # 支持部分更新
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """删除文章"""
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LoginView(APIView):
    """用户登录视图"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        """用户登录"""
        username = request.data.get('username')
        password = request.data.get('password')
        
        from django.contrib.auth import authenticate
        user = authenticate(username=username, password=password)
        
        if user is not None:
            from django.contrib.auth import login
            login(request, user)
            role = 'ADMIN' if getattr(user, 'is_superuser', False) else 'USER'
            return Response(
                {
                    'message': 'Login successful',
                    'user': CustomUserSerializer(user).data,
                    'role': role,
                },
                status=status.HTTP_200_OK,
            )
        else:
            return Response({'message': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class FileViewSet(viewsets.ModelViewSet):
    """文件管理API视图"""
    from filemanager.models import UserFile
    from .serializers import FileSerializer
    queryset = UserFile.objects.all()
    serializer_class = FileSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get', 'post', 'delete']
    
    def get_queryset(self):
        """获取用户的文件列表"""
        if self.request.user.is_authenticated:
            return UserFile.objects.filter(user=self.request.user)
        return UserFile.objects.none()
    
    def create(self, request, *args, **kwargs):
        """上传文件"""
        from filemanager.models import UserFile
        from rest_framework.parsers import MultiPartParser, FormParser
        
        # 确保使用正确的解析器
        self.parser_classes = [MultiPartParser, FormParser]
        
        # 获取文件
        file = request.FILES.get('file')
        name = request.data.get('name', file.name if file else '')
        description = request.data.get('description', '')
        
        if not file:
            return Response({'message': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建文件记录
        user = request.user if request.user.is_authenticated else None
        user_file = UserFile.objects.create(
            user=user,
            file=file,
            name=name,
            description=description
        )
        
        # 返回文件信息
        return Response({
            'id': user_file.id,
            'name': user_file.name,
            'description': user_file.description,
            'file': user_file.file.url,
            'file_type': user_file.file_type,
            'size': user_file.size,
            'uploaded_at': user_file.uploaded_at
        }, status=status.HTTP_201_CREATED)
    
    def list(self, request, *args, **kwargs):
        """获取文件列表"""
        queryset = self.get_queryset()
        files_data = []
        for file in queryset:
            files_data.append({
                'id': file.id,
                'name': file.name,
                'description': file.description,
                'file': file.file.url,
                'file_type': file.file_type,
                'size': file.size,
                'uploaded_at': file.uploaded_at
            })
        return Response(files_data)
    
    def retrieve(self, request, *args, **kwargs):
        """获取文件详情"""
        instance = self.get_object()
        return Response({
            'id': instance.id,
            'name': instance.name,
            'description': instance.description,
            'file': instance.file.url,
            'file_type': instance.file_type,
            'size': instance.size,
            'uploaded_at': instance.uploaded_at
        })
    
    def destroy(self, request, *args, **kwargs):
        """删除文件"""
        instance = self.get_object()
        # 删除实际文件
        if instance.file:
            import os
            if os.path.exists(instance.file.path):
                os.remove(instance.file.path)
        # 删除数据库记录
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class APIKeyViewSet(viewsets.ModelViewSet):
    """API密钥管理API视图"""
    from .models import APIKey
    from .serializers import APIKeySerializer
    queryset = APIKey.objects.all()
    serializer_class = APIKeySerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete']
    
    def get_queryset(self):
        """获取用户的API密钥列表"""
        return APIKey.objects.filter(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """创建API密钥"""
        from .models import APIKey
        
        name = request.data.get('name')
        expires_at = request.data.get('expires_at')
        
        if not name:
            return Response({'message': 'Name is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建API密钥
        api_key = APIKey.objects.create(
            user=request.user,
            name=name,
            expires_at=expires_at
        )
        
        # 返回API密钥信息
        return Response({
            'id': api_key.id,
            'name': api_key.name,
            'key': api_key.key,
            'created_at': api_key.created_at,
            'expires_at': api_key.expires_at,
            'is_active': api_key.is_active
        }, status=status.HTTP_201_CREATED)
    
    def list(self, request, *args, **kwargs):
        """获取API密钥列表"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def retrieve(self, request, *args, **kwargs):
        """获取API密钥详情"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """删除API密钥"""
        instance = self.get_object()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
