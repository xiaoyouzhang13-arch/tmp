from rest_framework import serializers
from accounts.models import CustomUser
from blog.models import Post, Comment, Category, Tag
from forum.models import Forum, Topic, Post as ForumPost


class CustomUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'bio', 'avatar', 'phone_number', 'date_of_birth')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description')


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class CommentSerializer(serializers.ModelSerializer):
    author = CustomUserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'author', 'content', 'parent', 'created_at')


class PostSerializer(serializers.ModelSerializer):
    author = CustomUserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(read_only=True, many=True)
    comments = CommentSerializer(read_only=True, many=True)

    class Meta:
        model = Post
        fields = ('id', 'title', 'slug', 'content', 'excerpt', 'author', 'category', 'tags', 'featured_image', 'publish_date')


class ForumSerializer(serializers.ModelSerializer):
    class Meta:
        model = Forum
        fields = ('id', 'name', 'slug', 'description')


class ForumPostSerializer(serializers.ModelSerializer):
    author = CustomUserSerializer(read_only=True)

    class Meta:
        model = ForumPost
        fields = ('id', 'author', 'content', 'created_at')


class TopicSerializer(serializers.ModelSerializer):
    author = CustomUserSerializer(read_only=True)
    forum = ForumSerializer(read_only=True)
    posts = ForumPostSerializer(read_only=True, many=True)

    class Meta:
        model = Topic
        fields = ('id', 'title', 'slug', 'content', 'author', 'forum', 'is_sticky', 'is_closed', 'views', 'created_at')


class PaperGridPostSerializer(serializers.ModelSerializer):
    """PaperGrid前端API序列化器"""
    
    class Meta:
        model = Post
        fields = ('id', 'title', 'content', 'excerpt', 'category', 'tags', 'featured_image', 'is_published', 'publish_date')
        extra_kwargs = {
            'category': {'required': False},
            'tags': {'required': False},
            'featured_image': {'required': False},
        }
    
    def create(self, validated_data):
        """创建文章"""
        # 处理标签
        tags_data = validated_data.pop('tags', [])
        post = Post.objects.create(**validated_data)
        
        # 添加标签
        for tag_data in tags_data:
            if isinstance(tag_data, dict) and 'id' in tag_data:
                try:
                    tag = Tag.objects.get(id=tag_data['id'])
                    post.tags.add(tag)
                except Tag.DoesNotExist:
                    pass
            elif isinstance(tag_data, int):
                try:
                    tag = Tag.objects.get(id=tag_data)
                    post.tags.add(tag)
                except Tag.DoesNotExist:
                    pass
        
        return post
    
    def update(self, instance, validated_data):
        """更新文章"""
        # 处理标签
        tags_data = validated_data.pop('tags', None)
        
        # 更新其他字段
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # 更新标签
        if tags_data is not None:
            instance.tags.clear()
            for tag_data in tags_data:
                if isinstance(tag_data, dict) and 'id' in tag_data:
                    try:
                        tag = Tag.objects.get(id=tag_data['id'])
                        instance.tags.add(tag)
                    except Tag.DoesNotExist:
                        pass
                elif isinstance(tag_data, int):
                    try:
                        tag = Tag.objects.get(id=tag_data)
                        instance.tags.add(tag)
                    except Tag.DoesNotExist:
                        pass
        
        return instance


class FileSerializer(serializers.ModelSerializer):
    """文件管理API序列化器"""
    class Meta:
        from filemanager.models import UserFile
        model = UserFile
        fields = ('id', 'name', 'description', 'file', 'file_type', 'size', 'uploaded_at')


class APIKeySerializer(serializers.ModelSerializer):
    """API密钥序列化器"""
    class Meta:
        from .models import APIKey
        model = APIKey
        fields = ('id', 'name', 'key', 'created_at', 'expires_at', 'is_active')
        read_only_fields = ('key', 'created_at')
