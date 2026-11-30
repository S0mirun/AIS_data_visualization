### 操船状況(OS: operation situation)の判定と、日をまたぐデータの連結
# 元: Program/Input.py の INFO_AROUND_OS, Program/subroutine.py の CONNECT, JUDGE_OS, OS_list
import numpy as np
import pandas as pd

# operation situation, 0:unknown, 1:run, 2:rest, 3:beathing, 4:unbeathing, 5:lowspeed1, 6:lowspeed2
OS_list = [
    'unknown',
    'run',
    'rest',
    'beathing',
    'unbeathing',
    'lowspeed1',
    'lowspeed2'
]


def INFO_AROUND_OS(TIME_SHERIES_DATA, target_OS, interval, min_speed, max_speed, columns_list, OS_tmp):
    jj_min = 0
    jj_max = 0
    tt = [0]

    # 判定に使う速度: SHIP_SPEED_JUDGE（ships.py の speed_source で選択）。無ければ GPS船速
    SPEED = TIME_SHERIES_DATA.get('SHIP_SPEED_JUDGE', TIME_SHERIES_DATA['SHIP_SPEED_GPS'])
    if OS_tmp is None:
        OS = np.zeros(len(SPEED), dtype = int)

        ## extraction of run and rest
        for i in range(len(TIME_SHERIES_DATA['TIME'])):
            if SPEED[i] < min_speed:
                if jj_min < interval:
                    OS[i - jj_min - 1:i] = 2
                    OS[i] = 2
                else:
                    OS[i] = 2
                jj_min = 0
                jj_max = 0
            elif SPEED[i] >= max_speed:
                if jj_max < interval:
                    OS[i - jj_max - 1:i] = 1
                    OS[i] = 1
                else:
                    OS[i] = 1
                jj_min = 0
                jj_max = 0
            else:
                if OS[i - max(jj_min, jj_max)-1] == 1:
                    jj_max += 1
                elif OS[i - max(jj_min, jj_max)-1] == 2:
                    jj_min += 1
        ## check the duration of rest or run by the interval
        count_1 = 0
        count_2 = 0
        SW = 0
        for i in range(len(OS)):
            if OS[i] == 0 and SW == 0:
                pass
            elif OS[i] == 1 and SW == 0:
                count_1 += 1
                SW = 1
            elif OS[i] == 1 and SW == 1:
                count_1 += 1
            elif not OS[i] == 1 and SW == 1:
                if count_1 < interval:
                    OS[i-count_1:i] = 0
                count_1 = 0
                SW = 0
            elif OS[i] == 2 and SW == 0:
                count_2 += 1
                SW = 2
            elif OS[i] == 2 and SW == 2:
                count_2 += 1
            elif not OS[i] == 2 and SW == 2:
                if count_2 < interval:
                    OS[i-count_2:i] = 0
                count_2 = 0
                SW = 0
    else:
        OS = OS_tmp

    ## classify the 4 OS, and the timing of change
    # get the timing of change OS
    for i in range(len(TIME_SHERIES_DATA['TIME'])):
        if OS[i] == OS[tt[-1]]:
            pass
        else:
            tt.append(i)
    tt.append(i)
    # classify the 4 OS
    for i in range(len(tt)-1):
        if OS[tt[i+1]] == 0:
            if OS[tt[i]] == 1 and OS[tt[i+2]] == 2:   # run to rest  → 3:beathing
                OS[tt[i+1]:tt[i+2]] = 3
            elif OS[tt[i]] == 2 and OS[tt[i+2]] == 1: # rest to run  → 4:unbeathing
                OS[tt[i+1]:tt[i+2]] = 4
            elif OS[tt[i]] == 1 and OS[tt[i+2]] == 1: # run to run   → 5:lowspeed1
                if (tt[i+2] - tt[i+1]) > interval:
                    OS[tt[i+1]:tt[i+2]] = 5
                else:
                    OS[tt[i+1]:tt[i+2]] = 1
            elif OS[tt[i]] == 2 and OS[tt[i+2]] == 2: # rest to rest → 6:lowspeed2
                if (tt[i+2] - tt[i+1]) > interval:
                    OS[tt[i+1]:tt[i+2]] = 6
                else:
                    OS[tt[i+1]:tt[i+2]] = 2

    ## fix the tt by the interval arrangement
    tt_renew = []
    for i in range(len(tt)):
        if i == 0:
            tt_renew.append(tt[i])
        elif not OS[tt[i]] == OS[tt[i-1]]:
            tt_renew.append(tt[i])
    tt = tt_renew

    ## determine and get info. of the target to plot
    tt_target     = []
    tt_target_end = []
    margin    = 20 # [min]
    for i in range(len(tt)-1):
        for j in range(len(target_OS)):
            if OS[tt[i]] == target_OS[j]:
                tt_target.append(tt[i])
                if tt[i+1] + margin >= tt[-1]:
                    tt_target_end.append(tt[-1])
                elif tt[i+1] + margin >= tt[i+2]:
                    tt_target_end.append(tt[i+2])
                else:
                    tt_target_end.append(tt[i+1] + margin)

    # get the rest_point
    tt_rest       = []
    tt_rest_end   = []
    Lat_rest      = []
    Long_rest     = []
    Psi_rest      = []

    target        = 2
    for i in range(len(tt)-1):
        if OS[tt[i]] == target:
            tt_rest.append(tt[i])
            tt_rest_end.append(tt[i+1])
            Lat_rest.append(np.mean(TIME_SHERIES_DATA['MS_NORTH_LATITUDE_DECIMAL'][tt[i]:tt[i+1]]))
            Long_rest.append(np.mean(TIME_SHERIES_DATA['MS_EAST_LONGITUDE_DECIMAL'][tt[i]:tt[i+1]]))
            Psi_rest.append(np.mean(TIME_SHERIES_DATA['HEAD_ANGLE_GYRO'][tt[i]:tt[i+1]]))

    # 修正: 空のDataFrameに1行ずつ concat すると pandas 2.x で FutureWarning が大量に出るため、一度に作成
    df_rest = pd.DataFrame({
        columns_list[0]: pd.DatetimeIndex([TIME_SHERIES_DATA['TIME'][t] for t in tt_rest]),
        columns_list[1]: np.array(Lat_rest, dtype=float),
        columns_list[2]: np.array(Long_rest, dtype=float),
        columns_list[3]: np.array([e - s for s, e in zip(tt_rest, tt_rest_end)], dtype=int),
        columns_list[4]: np.array(Psi_rest, dtype=float),
    }, columns = columns_list)

    TIME_SHERIES_DATA['OS']                 = OS
    TIME_SHERIES_DATA['tt']                 = tt
    TIME_SHERIES_DATA['df_rest']            = df_rest
    TIME_SHERIES_DATA['tt_target']          = tt_target
    TIME_SHERIES_DATA['tt_target_end']      = tt_target_end


def CONNECT(dict_base, dict_add):
    ## dict_base の後ろに dict_add の時系列を連結する
    # 修正: 元コードはキー数ぶん外側ループで繰り返し連結しており、dict_add が多重に連結されていた
    for key in list(dict_base.keys()):
        if key not in dict_add:
            continue
        base, add = dict_base[key], dict_add[key]
        if isinstance(base, pd.DatetimeIndex):
            dict_base[key] = pd.DatetimeIndex(np.concatenate([base.values, add.values]))
        elif isinstance(base, np.ndarray):
            dict_base[key] = np.concatenate([base, add])
        elif isinstance(base, pd.DataFrame):
            frames = [d for d in (base, add) if len(d) > 0]  # 空の表は除外（pandas 2.x の FutureWarning 対策）
            dict_base[key] = pd.concat(frames, ignore_index=True) if frames else base
        elif isinstance(base, list):
            dict_base[key] = list(base) + list(add)
        else:
            print(key, type(base))
    return dict_base


def JUDGE_OS(OS_base, OS_next, interval):
    ### run, rest, unknown → run, rest, unknown 9 patern
    last_OS_base  = 0
    first_OS_next = 0
    duration_0_base = 0
    duration_0_next = 0
    # get the OS_base's last OS
    for i in range(len(OS_base)-1):
        if not OS_base[-(i+1)] == 0:
            last_OS_base  = OS_base[-(i+1)]
            duration_0_base = i #[min]
            break
    # get the OS_next's first OS
    for i in range(len(OS_next)):
        if not OS_next[i] == 0:
            first_OS_next  = OS_next[i]
            duration_0_next = i #[min]
            break
    ### connect the OS overnight
    # stay 1:run or 2: rest if the duration is shorter than the interval
    duration_0 = duration_0_base + duration_0_next
    OS_judged = 0
    if (last_OS_base ==  first_OS_next) and duration_0 <= interval: # 1:run or 2: rest
        OS_judged = last_OS_base
    else:
        if last_OS_base == 1 and first_OS_next == 1: #1:run to 1:run
            OS_judged = 5 # 5:lowspeed1
        elif last_OS_base == 1 and first_OS_next == 2: #1:run to 2:rest
            OS_judged = 3 # 3:beathing
        elif last_OS_base == 2 and first_OS_next == 1: #2:rest to 1:run
            OS_judged = 4 # 4:unbeathing
        elif last_OS_base == 2 and first_OS_next == 2: #2:rest to 2:rest
            OS_judged = 6 # 6:lowspeed2

    ### save the change of OS_base and OS_next
    # 修正: duration が 0 のとき元コードの OS_base[-0:] は配列全体を上書きしていた
    if duration_0_base > 0:
        OS_base[-(duration_0_base):] = OS_judged
    OS_next[:duration_0_next]  = OS_judged
