from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models import Count, Prefetch, Q
from django.http import HttpRequest, JsonResponse
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt

from accounts.models import CustomUser
from blog.models import Comment, Post, Category, Tag


def _require_bridge_auth(request: HttpRequest) -> Optional[JsonResponse]:
    """
    PaperGrid 与 Django 之间的服务端桥接鉴权。

    约定：
    - Authorization: Bearer <PAPERGRID_BRIDGE_TOKEN>
    - PAPERGRID_BRIDGE_TOKEN 为空时（开发模式）允许。
    """
    expected = getattr(settings, "PAPERGRID_BRIDGE_TOKEN", "")
    if not expected:
        return None

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return JsonResponse({"error": "Unauthorized"}, status=401)

    token = auth_header[len("Bearer ") :].strip()
    if token != expected:
        return JsonResponse({"error": "Unauthorized"}, status=401)
    return None


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    if not dt:
        return None
    # Ensure ISO string so Next can consume it via new Date(...)
    if hasattr(dt, "isoformat"):
        return dt.isoformat()
    return str(dt)


def _estimate_reading_time_minutes(content: str) -> int:
    # Simple heuristic: ~200 Chinese characters per minute.
    if not content:
        return 1
    length = len(content.strip())
    return max(1, int(math.ceil(length / 200)))


def _author_dto(request: HttpRequest, user: CustomUser) -> Dict[str, Any]:
    image_url = None
    avatar = getattr(user, "avatar", None)
    if avatar:
        try:
            image_url = request.build_absolute_uri(avatar.url)
        except Exception:
            image_url = None
    return {
        "id": str(user.id),
        "name": getattr(user, "username", None) or getattr(user, "email", None),
        "email": getattr(user, "email", None),
        "image": image_url,
    }


def _tag_dto(tag: Tag) -> Dict[str, Any]:
    return {"id": str(tag.id), "name": tag.name, "slug": tag.slug}


def _category_dto(cat: Category) -> Dict[str, Any]:
    return {"id": str(cat.id), "name": cat.name, "slug": cat.slug, "description": cat.description}


def _post_dto(request: HttpRequest, post: Post, include_content: bool = False) -> Dict[str, Any]:
    author = post.author
    category = post.category
    tags = list(post.tags.all())

    cover_image_url = None
    featured_image = getattr(post, "featured_image", None)
    if featured_image:
        try:
            cover_image_url = request.build_absolute_uri(featured_image.url)
        except Exception:
            cover_image_url = None

    dto: Dict[str, Any] = {
        "id": str(post.id),
        "title": post.title,
        "slug": post.slug,
        "excerpt": post.excerpt,
        "coverImage": cover_image_url,
        "status": "PUBLISHED",
        "locale": "zh",
        "publishedAt": _to_iso(post.publish_date),
        "updatedAt": _to_iso(getattr(post, "updated_at", None)),
        "readingTime": _estimate_reading_time_minutes(post.content),
        "isProtected": False,
        "author": _author_dto(request, author),
        "category": _category_dto(category) if category else None,
        "postTags": [{"tag": _tag_dto(t)} for t in tags],
        "viewCount": {"count": 0},
    }

    if include_content:
        dto["content"] = post.content or ""
    return dto


def _post_slices_for_list(page: int, limit: int) -> Tuple[int, int]:
    safe_page = max(1, page)
    safe_limit = min(max(limit, 1), 50)
    skip = (safe_page - 1) * safe_limit
    return safe_page, skip


def _list_categories_dto() -> List[Dict[str, Any]]:
    # _count.posts should count only published posts.
    cats = (
        Category.objects.all()
        .annotate(_count_posts=Count("posts", filter=Q(posts__is_published=True)))
        .order_by("name")
    )
    return [
        {"id": str(c.id), "name": c.name, "slug": c.slug, "description": c.description, "_count": {"posts": c._count_posts}}
        for c in cats
    ]


def _list_tags_dto(limit: int = 20) -> List[Dict[str, Any]]:
    tags = (
        Tag.objects.all()
        .annotate(_count_posts=Count("posts", filter=Q(posts__is_published=True)))
        .order_by("-_count_posts", "name")[:limit]
    )
    return [
        {"id": str(t.id), "name": t.name, "slug": t.slug, "_count": {"posts": t._count_posts}}
        for t in tags
    ]


def _get_published_post_qs() -> Any:
    return Post.objects.filter(is_published=True)


def papergrid_public_posts(request: HttpRequest) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    page = int(request.GET.get("page", "1") or "1")
    limit = int(request.GET.get("limit", "12") or "12")
    search = (request.GET.get("search") or "").strip()
    category_slug = (request.GET.get("category") or "").strip()
    tag_slug = (request.GET.get("tag") or "").strip()

    safe_page, skip = _post_slices_for_list(page, limit)
    safe_limit = min(max(limit, 1), 50)

    qs = _get_published_post_qs()
    if search:
        qs = qs.filter(
            Q(title__icontains=search)
            | Q(excerpt__icontains=search)
            | Q(content__icontains=search)
            | Q(tags__name__icontains=search)
        ).distinct()
    if category_slug:
        qs = qs.filter(category__slug=category_slug)
    if tag_slug:
        qs = qs.filter(tags__slug=tag_slug)

    total = qs.count()

    # Optimize: fetch author/category/tags in one go.
    qs = qs.select_related("author", "category").prefetch_related("tags").order_by("-publish_date", "-id")
    posts = list(qs[skip : skip + safe_limit])

    # For filters panel, use aggregated lists (all categories, top tags).
    categories = _list_categories_dto()
    tags = _list_tags_dto(limit=20)

    return JsonResponse(
        {
            "posts": [
                {
                    **_post_dto(request, p, include_content=False),
                    # Post list only needs a few tags for card.
                    "postTags": [{"tag": _tag_dto(t)} for t in list(p.tags.all())[:5]],
                }
                for p in posts
            ],
            "pagination": {
                "page": safe_page,
                "limit": safe_limit,
                "total": total,
                "totalPages": int(math.ceil(total / safe_limit)) if safe_limit else 1,
            },
            "categories": categories,
            "tags": tags,
        }
    )


def papergrid_public_post_detail(request: HttpRequest, slug: str) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    # Note: include only published posts.
    try:
        post = (
            Post.objects.select_related("author", "category")
            .prefetch_related("tags")
            .get(slug=slug, is_published=True)
        )
    except Post.DoesNotExist:
        return JsonResponse({"error": "Not Found"}, status=404)

    # Prev/next by publish_date + id for stable ordering
    prev = (
        Post.objects.filter(is_published=True)
        .filter(Q(publish_date__lt=post.publish_date) | Q(publish_date=post.publish_date, id__lt=post.id))
        .order_by("-publish_date", "-id")
        .select_related("author", "category")
        .prefetch_related("tags")
        .first()
    )
    next_ = (
        Post.objects.filter(is_published=True)
        .filter(Q(publish_date__gt=post.publish_date) | Q(publish_date=post.publish_date, id__gt=post.id))
        .order_by("publish_date", "id")
        .select_related("author", "category")
        .prefetch_related("tags")
        .first()
    )

    # Related posts: same category, fallback to shared tags.
    related_qs = (
        Post.objects.filter(is_published=True)
        .exclude(id=post.id)
        .select_related("author", "category")
        .prefetch_related("tags")
    )
    if post.category_id:
        related_qs = related_qs.filter(category_id=post.category_id)
    else:
        related_tags = list(post.tags.all())
        if related_tags:
            related_qs = related_qs.filter(tags__in=related_tags).distinct()

    related = list(related_qs.order_by("-publish_date", "-id")[:4])

    return JsonResponse(
        {
            "post": _post_dto(request, post, include_content=True),
            "prevPost": _post_dto(request, prev, include_content=False) if prev else None,
            "nextPost": _post_dto(request, next_, include_content=False) if next_ else None,
            "relatedPosts": [_post_dto(request, p, include_content=False) for p in related],
        }
    )


def _map_comment_status(is_approved: bool) -> str:
    return "APPROVED" if is_approved else "PENDING"


def _comment_dto(request: HttpRequest, c: Comment, include_author: bool = True) -> Dict[str, Any]:
    author_dto = _author_dto(request, c.author) if include_author and c.author else None
    author_name = None
    author_email = None
    if c.author:
        author_name = getattr(c.author, "username", None)
        author_email = getattr(c.author, "email", None)
    return {
        "id": str(c.id),
        "content": c.content,
        "status": _map_comment_status(c.is_approved),
        "createdAt": _to_iso(c.created_at),
        "authorName": author_name,
        "authorEmail": author_email,
        "parentId": str(c.parent_id) if getattr(c, "parent_id", None) else None,
        "author": author_dto,
        "post": {"id": str(c.post_id), "title": c.post.title, "slug": c.post.slug} if c.post_id else None,
    }


def _get_or_create_user_by_email(author_name: Optional[str], author_email: Optional[str]) -> Optional[CustomUser]:
    # PaperGrid 会在“未登录匿名评论”时传 authorEmail；但登录态下未必有 email。
    # 因此：优先用 email 创建，其次用 authorName 创建一个临时用户。
    if author_email:
        normalized = author_email.strip().lower()
        user, _created = CustomUser.objects.get_or_create(
            email=normalized,
            defaults={
                "username": normalized.split("@")[0][:150] or normalized[:150],
                "first_name": author_name or "",
            },
        )
    else:
        if not author_name:
            return None
        username = (author_name.strip() or "papergrid-user")[:150]
        user, _created = CustomUser.objects.get_or_create(
            username=username,
            defaults={"email": ""},
        )
        if author_name:
            user.first_name = author_name
    if author_name:
        # Best effort: keep username stable, store first_name as display name if possible.
        user.first_name = author_name
    user.set_unusable_password()
    user.save()
    return user


def papergrid_comments_list_or_create(request: HttpRequest) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    slug = (request.GET.get("slug") or "").strip()
    if not slug:
        return JsonResponse({"error": "Missing slug"}, status=400)

    try:
        post = Post.objects.get(slug=slug, is_published=True)
    except Post.DoesNotExist:
        return JsonResponse({"error": "Post not found"}, status=404)

    if request.method == "GET":
        # Public: only approved comments.
        comments = (
            Comment.objects.filter(post_id=post.id, is_approved=True)
            .select_related("author", "post", "parent")
            .order_by("created_at")
        )
        return JsonResponse({"comments": [_comment_dto(request, c, include_author=True) for c in comments]})

    if request.method == "POST":
        try:
            payload = request.body.decode("utf-8")
        except Exception:
            payload = ""
        import json

        try:
            body = json.loads(payload) if payload else {}
        except json.JSONDecodeError:
            body = {}

        content = (body.get("content") or "").strip()
        parent_id = body.get("parentId") or body.get("parent_id") or None
        status = body.get("status") or "PENDING"
        author_name = body.get("authorName") or None
        author_email = body.get("authorEmail") or None

        if not content:
            return JsonResponse({"error": "content required"}, status=400)
        if len(content) > 1000:
            return JsonResponse({"error": "content too long"}, status=400)

        # Django comment model requires an author FK.
        user = _get_or_create_user_by_email(author_name, author_email)
        if not user:
            return JsonResponse({"error": "authorName or authorEmail required"}, status=400)

        is_approved = status == "APPROVED"

        parent_comment = None
        if parent_id:
            try:
                parent_comment = Comment.objects.get(id=int(parent_id), post_id=post.id, is_approved=True)
            except Exception:
                parent_comment = None
            if not parent_comment:
                return JsonResponse({"error": "parent comment not found or not approved"}, status=400)

        comment = Comment.objects.create(
            post=post,
            author=user,
            content=content,
            parent=parent_comment,
            is_approved=is_approved,
        )

        # Ensure relation hydrated for dto.
        comment.refresh_from_db()
        comment = (
            Comment.objects.select_related("author", "post", "parent")
            .get(id=comment.id)
        )
        return JsonResponse({"comment": _comment_dto(request, comment, include_author=True)})

    return JsonResponse({"error": "Method not allowed"}, status=405)


def papergrid_comments_recent(request: HttpRequest) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    limit = int(request.GET.get("limit", "5") or "5")
    limit = min(max(limit, 1), 10)

    comments = (
        Comment.objects.filter(is_approved=True)
        .select_related("author", "post")
        .order_by("-created_at")[:limit]
    )
    return JsonResponse({"comments": [_comment_dto(request, c, include_author=True) for c in comments]})


def papergrid_admin_comments_list(request: HttpRequest) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    page = int(request.GET.get("page", "1") or "1")
    limit = int(request.GET.get("limit", "20") or "20")
    status = (request.GET.get("status") or "").strip().upper() or None

    page, skip = _post_slices_for_list(page, limit)
    safe_limit = min(max(limit, 1), 50)

    qs = Comment.objects.select_related("author", "post").order_by("-created_at")
    if status:
        if status == "APPROVED":
            qs = qs.filter(is_approved=True)
        else:
            qs = qs.filter(is_approved=False)

    total = qs.count()
    comments = list(qs[skip : skip + safe_limit])

    return JsonResponse(
        {
            "comments": [_comment_dto(request, c, include_author=True) for c in comments],
            "pagination": {
                "page": page,
                "limit": safe_limit,
                "total": total,
                "totalPages": int(math.ceil(total / safe_limit)) if safe_limit else 1,
            },
        }
    )


def papergrid_admin_comment_detail(request: HttpRequest, comment_id: int) -> JsonResponse:
    auth = _require_bridge_auth(request)
    if auth:
        return auth

    if request.method == "DELETE":
        try:
            Comment.objects.get(id=comment_id).delete()
        except Comment.DoesNotExist:
            return JsonResponse({"error": "Not Found"}, status=404)
        return JsonResponse({"success": True})

    if request.method == "PATCH":
        import json

        try:
            body = json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            body = {}
        status = (body.get("status") or "").strip().upper()
        if not status:
            return JsonResponse({"error": "Missing status"}, status=400)

        try:
            c = Comment.objects.select_related("author", "post", "parent").get(id=comment_id)
        except Comment.DoesNotExist:
            return JsonResponse({"error": "Not Found"}, status=404)

        # Django only has is_approved. Map others to not-approved.
        c.is_approved = status == "APPROVED"
        c.save(update_fields=["is_approved"])

        c = (
            Comment.objects.select_related("author", "post", "parent")
            .get(id=c.id)
        )
        return JsonResponse({"comment": _comment_dto(request, c, include_author=True)})

    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def papergrid_auth_login(request: HttpRequest) -> JsonResponse:
    """
    PaperGrid 的 credentials 登录适配：
    - 入参：{ email | username, password }
    - 出参：{ user: { email, name, id, role } }
    """
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        import json

        raw = request.body.decode("utf-8") if request.body else ""
        body = json.loads(raw or "{}")
    except Exception:
        body = {}

    identifier = (body.get("email") or body.get("username") or "").strip()
    password = (body.get("password") or "").strip()

    if not identifier or not password:
        return JsonResponse({"error": "Missing credentials"}, status=400)

    # 允许用户用 email 或 username 登录
    user = (
        CustomUser.objects.filter(email__iexact=identifier).first()
        or CustomUser.objects.filter(username__iexact=identifier).first()
    )
    if not user:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    auth_user = authenticate(username=user.username, password=password)
    if not auth_user:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    role = "ADMIN" if getattr(auth_user, "is_superuser", False) else "USER"

    return JsonResponse(
        {
            "user": {
                "id": str(auth_user.id),
                "email": auth_user.email,
                "name": auth_user.get_full_name() or auth_user.username,
                "role": role,
            }
        }
    )

