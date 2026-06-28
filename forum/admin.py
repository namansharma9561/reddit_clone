from django.contrib import admin

from .models import Comment, Community, Post, Vote


class PostInline(admin.TabularInline):
    model = Post
    extra = 0
    fields = ('title', 'author', 'created_at')
    readonly_fields = ('created_at',)
    show_change_link = True


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_name', 'creator', 'member_count', 'created_at')
    search_fields = ('name', 'display_name')
    prepopulated_fields = {'name': ('display_name',)}
    inlines = [PostInline]


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'community', 'score', 'comment_count', 'created_at')
    list_filter = ('community', 'created_at')
    search_fields = ('title', 'body')
    date_hierarchy = 'created_at'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'author', 'post', 'parent', 'score', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('body',)


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'comment', 'value')
    list_filter = ('value',)
