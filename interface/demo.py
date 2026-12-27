"""Scores fictifs pour les démonstrations du tournoi."""
import random


def scores_aleatoires():
    sets = []
    s1, s2 = 0, 0
    while s1 < 3 and s2 < 3:
        perdant = random.randint(0, 9)
        if random.choice([True, False]):
            sets.append((11, perdant))
            s1 += 1
        else:
            sets.append((perdant, 11))
            s2 += 1
    return sets
