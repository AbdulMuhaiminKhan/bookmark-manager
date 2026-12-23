from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .models import Bookmark


class BookmarkTests(TestCase):
    def setUp(self):
        cache.clear()
        self.home = reverse('bookmark-list')
        self.django = Bookmark.objects.create(url='https://www.djangoproject.com/start/', title='Django tutorial')
        self.nginx = Bookmark.objects.create(url='https://nginx.org/en/docs/', title='Reverse proxy guide')

    def titles(self, **params):
        return [b.title for b in self.client.get(self.home, params).context['bookmarks']]

    def test_newest_first(self):
        self.assertEqual(self.titles(), ['Reverse proxy guide', 'Django tutorial'])

    def test_add(self):
        self.client.post(reverse('bookmark-add'), {'url': 'https://redis.io/', 'title': 'Redis'})
        self.assertEqual(self.titles()[0], 'Redis')

    def test_bad_address_is_refused_with_a_message(self):
        response = self.client.post(reverse('bookmark-add'), {'url': 'javascript:alert(1)', 'title': 'x'})
        self.assertContains(response, 'Enter a valid URL')
        self.assertEqual(Bookmark.objects.count(), 2)

    def test_edit_shows_up_although_the_list_was_cached(self):
        self.titles()
        self.client.post(reverse('bookmark-edit', args=[self.nginx.pk]), {'url': self.nginx.url, 'title': 'Nginx docs'})
        self.assertIn('Nginx docs', self.titles())

    def test_delete_needs_a_post(self):
        url = reverse('bookmark-delete', args=[self.django.pk])
        self.client.get(url)
        self.assertEqual(Bookmark.objects.count(), 2)
        self.client.post(url)
        self.assertEqual(self.titles(), ['Reverse proxy guide'])

    def test_favorite_toggles_and_filters(self):
        url = reverse('bookmark-favorite', args=[self.django.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertEqual(self.titles(favorites=1), ['Django tutorial'])
        self.client.post(url)
        self.assertEqual(self.titles(favorites=1), [])

    def test_search_looks_at_titles_and_addresses(self):
        self.assertEqual(self.titles(q='TUTORIAL'), ['Django tutorial'])
        self.assertEqual(self.titles(q='nginx.org'), ['Reverse proxy guide'])
        self.assertContains(self.client.get(self.home, {'q': 'zzz'}), 'Nothing matches')

    def test_second_visit_comes_from_the_cache(self):
        self.client.get(self.home)
        with self.assertNumQueries(0):
            self.client.get(self.home)

    def test_probes(self):
        self.assertEqual(self.client.get('/health/').json()['status'], 'healthy')
        self.assertEqual(self.client.get('/ready/').json(), {'ready': True})
        self.assertEqual(self.client.get('/live/').json(), {'alive': True})
