"""Deck 2: where the crew eats, sleeps, washes and spends its evenings."""
from dataclasses import replace

from rooms.base import plan, shell
from rooms.kit import HAB
from rooms.registry import room


@room('crew-mess')
def crew_mess():
    r = plan('crew-mess')
    style = replace(HAB, low='#b4623f', high='#e2dac8', rib='#a9a695', ceiling='#d6d4ca')
    shell(r, style, 11, floor_mat='vinyl', floor_tint='#b9b2a2')
    return r
