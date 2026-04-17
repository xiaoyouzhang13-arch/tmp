import os
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fullwebproject.settings')
django.setup()

from blog.models import Post

# C++文章的slug列表
cpp_post_slugs = [
    "cpp11-new-features",
    "cpp-memory-management",
    "cpp-stl-containers",
    "cpp-multithreading",
    "cpp-oop-best-practices",
    "cpp-template-programming",
    "cpp-exception-handling",
    "cpp-performance-optimization",
    "cpp-vs-c",
    "cpp20-new-features"
]

# 删除文章
for slug in cpp_post_slugs:
    try:
        post = Post.objects.get(slug=slug)
        post.delete()
        print(f"成功删除文章: {post.title}")
    except Post.DoesNotExist:
        print(f"文章 {slug} 不存在，跳过")
    except Exception as e:
        print(f"删除文章 {slug} 失败: {e}")

print("\nC++博客文章删除完成！")
