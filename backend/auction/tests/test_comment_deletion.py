from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from auction.models import Bid, Comment, Lot

User = get_user_model()


class CommentDeletionTests(TestCase):
    def setUp(self):
        self.author, self.other, self.admin = [
            User.objects.create_user(email=f'{n}@ukma.edu.ua', password='x', first_name=n, is_staff=n == 'admin')
            for n in ('author', 'other', 'admin')
        ]
        self.lot = Lot.objects.create(user=self.other, last_bet=50)
        self.comment = Comment.objects.create(user=self.author, lot=self.lot, text='секрет')
        self.reply = Comment.objects.create(user=self.other, lot=self.lot, text='re', parent=self.comment)
        self.bid = Bid.objects.create(user=self.author, lot=self.lot, amount=50)
        self.bid_comment = Comment.objects.create(user=self.author, lot=self.lot, text='моя', bid=self.bid)

    def delete(self, user, comment):
        client = APIClient()
        client.force_authenticate(user)
        return client.delete(f'/comments/{comment.id}/').status_code

    def shown(self):
        client = APIClient()
        client.force_authenticate(self.other)
        return {c['id']: c for c in client.get(f'/lots/{self.lot.id}/').data['comments']}

    def test_author_leaves_a_placeholder_with_name_but_no_text(self):
        self.assertEqual(self.delete(self.author, self.comment), 204)
        self.comment.refresh_from_db()
        self.assertIsNone(self.comment.text)
        c = self.shown()[self.comment.id]
        self.assertTrue(c['is_deleted'])
        self.assertEqual((c['user_name'].strip(), c['text']), ('author', None))
        self.assertIn(self.reply.id, self.shown())

    def test_author_cannot_delete_a_bid(self):
        self.assertEqual(self.delete(self.author, self.bid_comment), 400)
        self.assertEqual(self.shown()[self.bid_comment.id]['text'], 'моя')

    def test_strangers_and_banned_cannot_delete(self):
        self.assertEqual(self.delete(self.other, self.comment), 403)
        self.author.is_banned = True
        self.author.save()
        self.assertEqual(self.delete(self.author, self.comment), 403)
        self.assertFalse(self.shown()[self.comment.id]['is_deleted'])

    def test_admin_removes_without_a_trace(self):
        self.assertEqual(self.delete(self.admin, self.comment), 204)
        self.assertEqual(list(self.shown()), [self.bid_comment.id])

    def test_admin_can_clear_an_authors_placeholder(self):
        self.delete(self.author, self.comment)
        self.assertEqual(self.delete(self.admin, self.comment), 204)
        self.assertNotIn(self.comment.id, self.shown())

    def test_admin_removes_only_the_text_of_a_bid(self):
        self.assertEqual(self.delete(self.admin, self.bid_comment), 204)
        c = self.shown()[self.bid_comment.id]
        self.assertEqual((c['text'], c['bid'], c['is_deleted']), (None, 50, False))
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.last_bet, 50)

    def test_nobody_can_reply_to_a_deleted_comment(self):
        self.delete(self.author, self.comment)
        client = APIClient()
        client.force_authenticate(self.other)
        for path in (f'/lots/{self.lot.id}/', '/mylot/'):
            r = client.post(path, {'text': 'x', 'parent': self.comment.id}, format='json')
            self.assertEqual(r.status_code, 404, path)
