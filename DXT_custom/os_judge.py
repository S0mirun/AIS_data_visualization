import numpy as np


def JUDGE_MOTION(timeline, events, voyages, max_speed):
    OS = np.where(timeline['SHIP_SPEED_JUDGE'] >= max_speed, 1, 5)
    for v in voyages:
        if v.confirmed:
            OS[v.start:v.berthing] = 3
    for e in events:
        OS[e.start:e.end + 1] = 2
    OS[~timeline['OBSERVED']] = 0
    return OS
