from django.views.decorators.http import require_POST
from django.views.generic import ListView, CreateView, DeleteView, UpdateView
from django.urls import reverse_lazy
from django.core.cache import cache
from django.http import JsonResponse
from django.db import connection
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from .models import Bookmark


def health_check(request):
    """
    Health check endpoint for monitoring and load balancers.
    Tests database and cache connectivity.

    Returns:
        - 200: All systems operational
        - 503: One or more services unavailable
    """
    health_status = {
        'status': 'healthy',
        'services': {}
    }
    http_status = 200

    # Test database
    try:
        connection.ensure_connection()
        health_status['services']['database'] = 'ok'
    except Exception:
        health_status['services']['database'] = 'error'
        health_status['status'] = 'unhealthy'
        http_status = 503

    # Test cache (Redis)
    try:
        cache.set('health_check', 'ok', 10)
        cached = cache.get('health_check')
        if cached == 'ok':
            health_status['services']['cache'] = 'ok'
        else:
            health_status['services']['cache'] = 'error: cache get failed'
            health_status['status'] = 'unhealthy'
            http_status = 503
    except Exception:
        health_status['services']['cache'] = 'error'
        health_status['status'] = 'unhealthy'
        http_status = 503

    # Test bookmark model
    try:
        Bookmark.objects.count()
        health_status['services']['bookmarks'] = 'ok'
    except Exception:
        health_status['services']['bookmarks'] = 'error'
        health_status['status'] = 'unhealthy'
        http_status = 503

    return JsonResponse(health_status, status=http_status)


def ready(request):
    """
    Kubernetes readiness probe.
    Returns 200 if ready to accept traffic.
    """
    try:
        connection.ensure_connection()
        return JsonResponse({'ready': True})
    except Exception:
        return JsonResponse({'ready': False}, status=503)


def live(request):
    """
    Kubernetes liveness probe.
    Returns 200 if container is alive (not deadlocked).
    """
    return JsonResponse({'alive': True})


LIST_CACHE_KEY = 'all_bookmarks'


class BookmarkListView(ListView):
    model = Bookmark
    template_name = 'core/bookmark_list.html'
    context_object_name = 'bookmarks'

    def get_queryset(self):
        self.query = self.request.GET.get('q', '').strip()
        self.favorites = 'favorites' in self.request.GET
        bookmarks = Bookmark.objects.order_by('-created_at')
        if self.favorites:
            bookmarks = bookmarks.filter(favorite=True)
        if self.query:
            bookmarks = bookmarks.filter(Q(title__icontains=self.query) | Q(url__icontains=self.query))
        if self.query or self.favorites:
            return bookmarks
        # Only the full list is cached. Every change clears it, so 60 seconds is just a safety net.
        return cache.get_or_set(LIST_CACHE_KEY, lambda: list(bookmarks), timeout=60)

    def get_context_data(self, **kwargs):
        return super().get_context_data(query=self.query, favorites=self.favorites, **kwargs)


class ClearsListCache:
    """For views that change bookmarks: drop the cached list once the change is saved."""
    success_url = reverse_lazy('bookmark-list')

    def form_valid(self, form):
        response = super().form_valid(form)
        cache.delete(LIST_CACHE_KEY)
        return response


class BookmarkCreateView(ClearsListCache, CreateView):
    model = Bookmark
    fields = ['url', 'title']
    template_name = 'core/bookmark_form.html'


class BookmarkUpdateView(ClearsListCache, UpdateView):
    model = Bookmark
    fields = ['url', 'title']
    template_name = 'core/bookmark_form.html'


class BookmarkDeleteView(ClearsListCache, DeleteView):
    model = Bookmark
    template_name = 'core/bookmark_confirm_delete.html'


@require_POST
def toggle_favorite(request, pk):
    bookmark = get_object_or_404(Bookmark, pk=pk)
    bookmark.favorite = not bookmark.favorite
    bookmark.save(update_fields=['favorite'])
    cache.delete(LIST_CACHE_KEY)
    return redirect('bookmark-list')
