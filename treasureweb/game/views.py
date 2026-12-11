import random
from urllib.parse import urlencode

from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse

from .models import Player, Tile

SIZE = 10
BARRIER, TREASURE, BLANK = '*', '$', '_'
DELTAS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}


def index(request):
    players = Player.objects.order_by('name')
    return render(request, 'game/index.html', {'players': players})


@transaction.atomic
def create(request):
    Tile.objects.all().delete()
    Player.objects.all().delete()

    grid = [[BLANK] * SIZE for _ in range(SIZE)]
    for _ in range(5):                          
        r, c = random.randrange(SIZE), random.randrange(SIZE)
        for dr in (0, 1):
            for dc in (0, 1):
                grid[(r + dr) % SIZE][(c + dc) % SIZE] = BARRIER

    free = [(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c] == BLANK]
    random.shuffle(free)
    for r, c in free[:4]:                      
        grid[r][c] = TREASURE
    for name, (r, c) in zip(('1', '2'), free[4:6]):   
        Player.objects.create(name=name, row=r, column=c)

    Tile.objects.bulk_create(
        Tile(row=r, column=c, value=grid[r][c])
        for r in range(SIZE) for c in range(SIZE))
    return redirect('index')


def display(request, player_id):
    players = list(Player.objects.order_by('name'))
    if str(player_id) not in [p.name for p in players]:
        return redirect('index')                

    grid = [[BLANK] * SIZE for _ in range(SIZE)]
    for t in Tile.objects.all():
        grid[t.row][t.column] = t.value
    for p in players:                           
        grid[p.row][p.column] = p.name

    return render(request, 'game/display.html', {
        'rows': [''.join(row) for row in grid],
        'players': players,
        'player_id': player_id,
        'msg': request.GET.get('msg', ''),
    })


@transaction.atomic         
def move(request, player_id):
    direction = request.POST.get('direction') or request.GET.get('direction')
    players = {p.name: p for p in Player.objects.select_for_update()}
    me = players.get(str(player_id))
    if me is None:
        return redirect('index')

    msg = ''
    if direction not in DELTAS:
        msg = 'Invalid direction.'
    else:
        dr, dc = DELTAS[direction]
        r, c = me.row + dr, me.column + dc
        tile = Tile.objects.select_for_update().filter(row=r, column=c).first()
        occupied = any((p.row, p.column) == (r, c)
                       for p in players.values() if p is not me)
        if tile is None:
            msg = "You can't leave the board."
        elif tile.value == BARRIER:
            msg = 'Blocked by a barrier.'
        elif occupied:
            msg = 'Blocked by the other player.'
        else:
            me.row, me.column = r, c
            if tile.value == TREASURE:          
                tile.value = BLANK
                tile.save()
                me.score += 1
            me.save()

    url = reverse('display', args=[player_id])
    if msg:
        url += '?' + urlencode({'msg': msg})
    return redirect(url)