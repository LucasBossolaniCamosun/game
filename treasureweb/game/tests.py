from django.test import TestCase
from django.urls import reverse

from .models import Player, Tile


class CreateTests(TestCase):
    def setUp(self):
        self.client.get(reverse('create'))

    def test_two_players_are_created(self):
        self.assertEqual(Player.objects.count(), 2)
        names = sorted(Player.objects.values_list('name', flat=True))
        self.assertEqual(names, ['1', '2'])
        for p in Player.objects.all():
            self.assertEqual(p.score, 0)

    def test_100_tiles_are_created(self):
        self.assertEqual(Tile.objects.count(), 100)

    def test_treasures_are_created(self):
        self.assertEqual(Tile.objects.filter(value='$').count(), 4)

    def test_players_start_on_blank_tiles(self):
        for p in Player.objects.all():
            tile = Tile.objects.get(row=p.row, column=p.column)
            self.assertEqual(tile.value, '_')

    def test_creating_again_resets_the_game(self):
        self.client.get(reverse('create'))
        self.assertEqual(Player.objects.count(), 2)
        self.assertEqual(Tile.objects.count(), 100)


class MoveTests(TestCase):
    def setUp(self):
        # Known starting point: empty board, P1 in the middle, P2 in a corner
        self.client.get(reverse('create'))
        Tile.objects.update(value='_')
        Player.objects.filter(name='1').update(row=5, column=5, score=0)
        Player.objects.filter(name='2').update(row=0, column=0, score=0)

    def move(self, player_id, direction):
        return self.client.post(reverse('move', args=[player_id]),
                                {'direction': direction})

    def position(self, name='1'):
        p = Player.objects.get(name=name)
        return (p.row, p.column)

    def set_tile(self, row, column, value):
        Tile.objects.filter(row=row, column=column).update(value=value)

    def test_player_moves_in_all_directions(self):
        cases = [('U', (4, 5)), ('D', (6, 5)), ('L', (5, 4)), ('R', (5, 6))]
        for direction, expected in cases:
            with self.subTest(direction=direction):
                Player.objects.filter(name='1').update(row=5, column=5)
                self.move(1, direction)
                self.assertEqual(self.position(), expected)

    def test_player_2_can_move(self):
        self.move(2, 'D')
        self.assertEqual(self.position('2'), (1, 0))

    def test_moving_onto_treasure_updates_score_and_removes_it(self):
        self.set_tile(5, 6, '$')
        self.move(1, 'R')
        self.assertEqual(self.position(), (5, 6))
        self.assertEqual(Player.objects.get(name='1').score, 1)
        self.assertEqual(Tile.objects.get(row=5, column=6).value, '_')

    def test_cannot_move_off_the_board(self):
        cases = [((0, 5), 'U'), ((9, 5), 'D'), ((5, 0), 'L'), ((5, 9), 'R')]
        for start, direction in cases:
            with self.subTest(start=start, direction=direction):
                Player.objects.filter(name='1').update(row=start[0],
                                                       column=start[1])
                self.move(1, direction)
                self.assertEqual(self.position(), start)

    def test_cannot_move_over_a_barrier(self):
        self.set_tile(5, 6, '*')
        self.move(1, 'R')
        self.assertEqual(self.position(), (5, 5))
        self.assertEqual(Tile.objects.get(row=5, column=6).value, '*')

    def test_cannot_move_onto_the_other_player(self):
        Player.objects.filter(name='2').update(row=5, column=6)
        self.move(1, 'R')
        self.assertEqual(self.position(), (5, 5))

    def test_invalid_direction_is_ignored(self):
        response = self.move(1, 'Z')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.position(), (5, 5))

    def test_unknown_player_is_redirected(self):
        response = self.move(3, 'U')
        self.assertEqual(response.status_code, 302)

    def test_display_page_shows_scores(self):
        response = self.client.get(reverse('display', args=[1]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Player 1 Score')
        self.assertContains(response, 'Player 2 Score')

    def test_display_without_a_game_redirects(self):
        Player.objects.all().delete()
        response = self.client.get(reverse('display', args=[1]))
        self.assertEqual(response.status_code, 302)
