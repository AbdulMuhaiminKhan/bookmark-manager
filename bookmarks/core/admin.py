from django.contrib import admin

from .models import Bookmark


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ['title', 'url', 'favorite', 'created_at']
    list_filter = ['favorite']
    search_fields = ['title', 'url']
