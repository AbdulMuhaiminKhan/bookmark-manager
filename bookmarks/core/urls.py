from django.urls import path
from .views import (
    BookmarkCreateView, BookmarkDeleteView, BookmarkListView, BookmarkUpdateView,
    health_check, live, ready, toggle_favorite,
)

urlpatterns = [
    path('', BookmarkListView.as_view(), name='bookmark-list'),
    path('add/', BookmarkCreateView.as_view(), name='bookmark-add'),
    path('<int:pk>/edit/', BookmarkUpdateView.as_view(), name='bookmark-edit'),
    path('<int:pk>/delete/', BookmarkDeleteView.as_view(), name='bookmark-delete'),
    path('<int:pk>/favorite/', toggle_favorite, name='bookmark-favorite'),
    path('health/', health_check, name='health-check'),
    path('ready/', ready, name='readiness-probe'),
    path('live/', live, name='liveness-probe'),
]
