from urllib.parse import urlsplit

from django.db import models


class Bookmark(models.Model):
    url = models.URLField()
    title = models.CharField(max_length=200)
    favorite = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    @property
    def domain(self):
        return (urlsplit(self.url).hostname or self.url).removeprefix('www.')
