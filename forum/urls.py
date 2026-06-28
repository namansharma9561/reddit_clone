from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('communities/', views.CommunityListView.as_view(), name='community_list'),
    path('communities/create/', views.create_community, name='create_community'),
    path('c/<slug:slug>/', views.community_detail, name='community_detail'),
    path('c/<slug:slug>/join/', views.toggle_membership, name='toggle_membership'),
    path('c/<slug:slug>/submit/', views.create_post, name='create_post'),
    path('post/<int:pk>/', views.PostDetailView.as_view(), name='post_detail'),
    path('post/<int:pk>/edit/', views.PostUpdateView.as_view(), name='post_edit'),
    path('post/<int:pk>/delete/', views.PostDeleteView.as_view(), name='post_delete'),
    path('post/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('comment/<int:pk>/delete/', views.delete_comment, name='delete_comment'),
    path('vote/<str:target_type>/<int:pk>/<str:direction>/', views.vote, name='vote'),
]
