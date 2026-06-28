from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CommentForm, CommunityForm, PostForm
from .models import Comment, Community, Post, Vote


def home(request):
    """Front page: posts from communities the user has joined, or all posts if logged out."""
    if request.user.is_authenticated and request.user.joined_communities.exists():
        posts = Post.objects.filter(community__in=request.user.joined_communities.all())
    else:
        posts = Post.objects.all()

    posts = posts.select_related('author', 'community').annotate(vote_total=Sum('votes__value'))

    sort = request.GET.get('sort', 'new')
    if sort == 'top':
        posts = posts.order_by('-vote_total', '-created_at')
    else:
        posts = posts.order_by('-created_at')

    paginator = Paginator(posts, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'forum/home.html', {
        'page_obj': page_obj,
        'sort': sort,
        'top_communities': Community.objects.all()[:5],
    })


class CommunityListView(ListView):
    """All communities, browsable for users looking for somewhere new to join."""
    model = Community
    template_name = 'forum/community_list.html'
    context_object_name = 'communities'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset()
        query = self.request.GET.get('q')
        if query:
            qs = qs.filter(display_name__icontains=query)
        return qs


def community_detail(request, slug):
    community = get_object_or_404(Community, name=slug)
    posts = community.posts.select_related('author').annotate(vote_total=Sum('votes__value'))

    sort = request.GET.get('sort', 'new')
    posts = posts.order_by('-vote_total', '-created_at') if sort == 'top' else posts.order_by('-created_at')

    paginator = Paginator(posts, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    is_member = request.user.is_authenticated and community.members.filter(pk=request.user.pk).exists()

    return render(request, 'forum/community_detail.html', {
        'community': community,
        'page_obj': page_obj,
        'sort': sort,
        'is_member': is_member,
    })


@login_required
def create_community(request):
    if request.method == 'POST':
        form = CommunityForm(request.POST)
        if form.is_valid():
            community = form.save(commit=False)
            community.creator = request.user
            community.save()
            community.members.add(request.user)
            messages.success(request, f"c/{community.name} has been created.")
            return redirect('community_detail', slug=community.name)
    else:
        form = CommunityForm()
    return render(request, 'forum/community_form.html', {'form': form})


@login_required
def toggle_membership(request, slug):
    community = get_object_or_404(Community, name=slug)
    if community.members.filter(pk=request.user.pk).exists():
        community.members.remove(request.user)
        messages.info(request, f"Left c/{community.name}.")
    else:
        community.members.add(request.user)
        messages.success(request, f"Joined c/{community.name}.")
    return redirect('community_detail', slug=slug)


class PostDetailView(DetailView):
    """A single post, with its full nested comment tree and a comment form."""
    model = Post
    template_name = 'forum/post_detail.html'
    context_object_name = 'post'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Only fetch top-level comments here; each comment template recursively renders its own replies
        context['top_level_comments'] = (
            self.object.comments.filter(parent__isnull=True)
            .select_related('author')
            .prefetch_related('replies__author', 'replies__replies')
        )
        context['comment_form'] = CommentForm()
        if self.request.user.is_authenticated:
            context['user_post_vote'] = Vote.objects.filter(
                post=self.object, user=self.request.user
            ).first()
        return context


@login_required
def create_post(request, slug):
    community = get_object_or_404(Community, name=slug)
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.community = community
            post.save()
            messages.success(request, "Post submitted.")
            return redirect('post_detail', pk=post.pk)
    else:
        form = PostForm()
    return render(request, 'forum/post_form.html', {'form': form, 'community': community})


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Edit a post. Authorization rule: only the original author may edit."""
    model = Post
    form_class = PostForm
    template_name = 'forum/post_form.html'

    def test_func(self):
        # UserPassesTestMixin calls this to decide if the current user is ALLOWED here.
        # This is authorization (what you can do), separate from authentication (who you are).
        post = self.get_object()
        return self.request.user == post.author

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied("You can only edit your own posts.")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['community'] = self.object.community
        context['editing'] = True
        return context

    def get_success_url(self):
        messages.success(self.request, "Post updated.")
        return self.object.get_absolute_url()


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete a post. Same authorization rule as editing: author only."""
    model = Post
    template_name = 'forum/post_confirm_delete.html'

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()
        raise PermissionDenied("You can only delete your own posts.")

    def get_success_url(self):
        messages.success(self.request, "Post deleted.")
        return self.object.community.get_absolute_url()


@login_required
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if request.user != comment.author:
        raise PermissionDenied("You can only delete your own comments.")
    post_pk = comment.post.pk
    if request.method == 'POST':
        comment.delete()
        messages.success(request, "Comment deleted.")
    return redirect('post_detail', pk=post_pk)


@login_required
def add_comment(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            parent_id = request.POST.get('parent_id')
            if parent_id:
                comment.parent = get_object_or_404(Comment, pk=parent_id, post=post)
            comment.save()
            messages.success(request, "Comment posted.")
    return redirect('post_detail', pk=pk)


@login_required
def vote(request, target_type, pk, direction):
    """Handles upvote/downvote for either a post or a comment.

    Clicking the same direction again removes the vote (toggle).
    Clicking the opposite direction switches it.
    """
    if request.method != 'POST':
        return HttpResponseForbidden()

    value = Vote.UPVOTE if direction == 'up' else Vote.DOWNVOTE

    if target_type == 'post':
        target = get_object_or_404(Post, pk=pk)
        existing = Vote.objects.filter(user=request.user, post=target).first()
    else:
        target = get_object_or_404(Comment, pk=pk)
        existing = Vote.objects.filter(user=request.user, comment=target).first()

    if existing and existing.value == value:
        existing.delete()
    elif existing:
        existing.value = value
        existing.save()
    else:
        Vote.objects.create(
            user=request.user,
            value=value,
            **({'post': target} if target_type == 'post' else {'comment': target}),
        )

    new_score = target.score

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'score': new_score})

    return redirect(request.META.get('HTTP_REFERER', 'home'))
