class overall:
    gridspace = 0
    minY_lat = 20.2
    maxY_lat = 45.4
    minY_long = 122.5
    maxY_long = 154.0
    name = '_all'
    type = 'all'

class Chiba_bay:
    gridspace = 1
    minY_lat  = 35.48
    maxY_lat  = 35.70
    minY_long = 139.88
    maxY_long = 140.20
    name = 'Chiba'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 35.575
        maxY_lat  = 35.615
        minY_long = 140.06
        maxY_long = 140.12
        name = 'Chiba_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 3
        minY_lat  = 35.6
        maxY_lat  = 35.605
        minY_long = 140.095
        maxY_long = 140.1
        name = 'Chiba_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 3
        minY_lat  = 35.595
        maxY_lat  = 35.6025
        minY_long = 140.075
        maxY_long = 140.085
        name = 'Chiba_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 3
        minY_lat  = 35.5925
        maxY_lat  = 35.6025
        minY_long = 140.1025
        maxY_long = 140.1075
        name = 'Chiba_port1C'
        showname = 'port1C'
        type = 'port'
    class port1D:
        gridspace = 3
        minY_lat  = 35.594
        maxY_lat  = 35.596
        minY_long = 140.102
        maxY_long = 140.103
        name = 'Chiba_port1D'
        showname = 'port1D'
        type = 'port'
    class port1E:
        gridspace = 3
        minY_lat  = 35.5935
        maxY_lat  = 35.5945
        minY_long = 140.1005
        maxY_long = 140.1015
        name = 'Chiba_port1E'
        showname = 'port1E'
        type = 'port'
    class port1F:
        gridspace = 3
        minY_lat  = 35.59
        maxY_lat  = 35.595
        minY_long = 140.11
        maxY_long = 140.115
        name = 'Chiba_port1F'
        showname = 'port1F'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat  = 35.52
        maxY_lat  = 35.57
        minY_long = 140.05
        maxY_long = 140.1
        name = 'Chiba_port2'
        showname = 'port2'
        type = 'area'
    class port2A:
        gridspace = 3
        minY_lat  = 35.5425
        maxY_lat  = 35.5475
        minY_long = 140.0775
        maxY_long = 140.0825
        name = 'Chiba_port2A'
        showname = 'port2A'
        type = 'port'
    class port2B:
        gridspace = 4
        minY_lat  = 35.533
        maxY_lat  = 35.5335
        minY_long = 140.0552
        maxY_long = 140.0557
        name = 'Chiba_port2B'
        showname = 'port2B'
        type = 'port'
    class port2C:
        gridspace = 4
        minY_lat  = 35.5325
        maxY_lat  = 35.533
        minY_long = 140.0563
        maxY_long = 140.0568
        name = 'Chiba_port2C'
        showname = 'port2C'
        type = 'port'
    class port2D:
        gridspace = 4
        minY_lat  = 35.53225
        maxY_lat  = 35.53275
        minY_long = 140.0567
        maxY_long = 140.0572
        name = 'Chiba_port2D'
        showname = 'port2D'
        type = 'port'
    port_list = [port1A, port1B, port1C, port1D, port1E, port1F, port2A, port2B, port2C, port2D, port1, port2]

class Sakai_bay:
    gridspace = 2
    minY_lat  = 34.50
    maxY_lat  = 34.62
    minY_long = 135.30
    maxY_long = 135.50
    name = 'Sakai'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.56522094663876
        maxY_lat  = 34.59452152626732
        minY_long = 135.39845772654675
        maxY_long = 135.4379442482241
        name = 'Sakai_port1'
        showname = 'port1'
        type = 'area'
    class port1ABC:
        gridspace = 3
        minY_lat  = 34.574
        maxY_lat  = 34.577
        minY_long = 135.425
        maxY_long = 135.43
        name = 'Sakai_port1ABC'
        showname = 'port1ABC'
        type = 'port'
    class port1A:
        gridspace = 4
        minY_lat  = 34.5763
        maxY_lat  = 34.5768
        minY_long = 135.4275
        maxY_long = 135.428
        name = 'Sakai_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat  = 34.5757
        maxY_lat  = 34.5762
        minY_long = 135.4272
        maxY_long = 135.428
        name = 'Sakai_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat  = 34.5742
        maxY_lat  = 34.5748
        minY_long = 135.4277
        maxY_long = 135.4282
        name = 'Sakai_port1C'
        showname = 'port1C'
        type = 'port'
    port_list = [port1, port1ABC, port1A, port1B, port1C]

class Yokkaichi_bay:
    gridspace = 2
    minY_lat  = 34.90
    maxY_lat  = 35.00
    minY_long = 136.60
    maxY_long = 136.75
    name = 'Yokkaichi'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.95
        maxY_lat  = 34.975
        minY_long = 136.635
        maxY_long = 136.665
        name = 'Yokkaichi_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 34.9714
        maxY_lat  = 34.9722
        minY_long = 136.65
        maxY_long = 136.651
        name = 'Yokkaichi_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat  = 34.969
        maxY_lat  = 34.97
        minY_long = 136.649
        maxY_long = 136.65
        name = 'Yokkaichi_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat  = 34.965
        maxY_lat  = 34.9658
        minY_long = 136.648
        maxY_long = 136.6485
        name = 'Yokkaichi_port1C'
        showname = 'port1C'
        type = 'port'
    class port1D:
        gridspace = 4
        minY_lat  = 34.96
        maxY_lat  = 34.9615
        minY_long = 136.646
        maxY_long = 136.648
        name = 'Yokkaichi_port1D'
        showname = 'port1D'
        type = 'port'
    class port1E:
        gridspace = 4
        minY_lat  = 34.959
        maxY_lat  = 34.96
        minY_long = 136.6455
        maxY_long = 136.6475
        name = 'Yokkaichi_port1E'
        showname = 'port1E'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat  = 34.935
        maxY_lat  = 34.952
        minY_long = 136.635
        maxY_long = 136.655
        name = 'Yokkaichi_port2'
        showname = 'port2'
        type = 'area'
    class port2A:
        gridspace = 4
        minY_lat  = 34.9445
        maxY_lat  = 34.9452
        minY_long = 136.641
        maxY_long = 136.6418
        name = 'Yokkaichi_port2A'
        showname = 'port2A'
        type = 'port'
    class port2B:
        gridspace = 4
        minY_lat  = 34.944
        maxY_lat  = 34.945
        minY_long = 136.6419
        maxY_long = 136.6425
        name = 'Yokkaichi_port2B'
        showname = 'port2B'
        type = 'port'
    class port2C:
        gridspace = 4
        minY_lat  = 34.9405
        maxY_lat  = 34.9415
        minY_long = 136.64
        maxY_long = 136.641
        name = 'Yokkaichi_port2C'
        showname = 'port2C'
        type = 'port'
    port_list = [port1A, port1B, port1C, port1D, port1E, port2A, port2B, port2C, port1, port2]

class Sakaide_bay:
    gridspace = 2
    minY_lat  = 34.25
    maxY_lat  = 34.45
    minY_long = 133.75
    maxY_long = 133.95
    name = 'Sakaide'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.34695110062708
        maxY_lat  = 34.357096497442946
        minY_long = 133.83303098958888
        maxY_long = 133.8485680967362
        name = 'Sakaide_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Okayama_bay:
    gridspace = 1
    minY_lat  = 34.40
    maxY_lat  = 34.65
    minY_long = 133.85
    maxY_long = 134.10
    name = 'Okayama'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.58
        maxY_lat  = 34.62
        minY_long = 133.94
        maxY_long = 134.04
        name = 'Okayama_port1'
        showname = 'port1'
        type = 'area'
    class port2:
        gridspace = 2
        minY_lat  = 34.595
        maxY_lat  = 34.60
        minY_long = 134.044
        maxY_long = 134.050
        name = 'Okayama_port2'
        showname = 'port2'
        type = 'area'
    port_list = [port1, port2]

class Hachinohe_bay:
    gridspace = 1
    minY_lat  = 40.45
    maxY_lat  = 40.70
    minY_long = 141.40
    maxY_long = 141.70
    name = 'Hachinohe'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 40.53
        maxY_lat  = 40.56
        minY_long = 141.50
        maxY_long = 141.53
        name = 'Hachinohe_port1'
        showname = 'port1'
        type = 'area'
    class port1ABC:
        gridspace = 3
        minY_lat  = 40.531698256042
        maxY_lat  = 40.54051165021113
        minY_long = 141.51416035834274
        maxY_long = 141.52786014813185
        name = 'Hachinohe_port1ABC'
        showname = 'port1ABC'
        type = 'port'
    class port1A:
        gridspace = 4
        minY_lat  = 40.5354
        maxY_lat  = 40.5358
        minY_long = 141.5195
        maxY_long = 141.5199
        name = 'Hachinohe_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat  = 40.5345
        maxY_lat  = 40.5349
        minY_long = 141.5207
        maxY_long = 141.5211
        name = 'Hachinohe_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat  = 40.5335
        maxY_lat  = 40.5339
        minY_long = 141.5218
        maxY_long = 141.5222
        name = 'Hachinohe_port1C'
        showname = 'port1C'
        type = 'port'
    port_list = [port1, port1A, port1B, port1C, port1ABC]

class Onahama_bay:
    gridspace = 1
    minY_lat  = 36.75
    maxY_lat  = 37.10
    minY_long = 140.75
    maxY_long = 141.20
    name = 'Onahama'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 36.92202886404798
        maxY_lat  = 36.93299596305954
        minY_long = 140.870814976456
        maxY_long = 140.87910616177314
        name = 'Onahama_port1'
        showname = 'port1'
        type = 'area'
    class port2:
        gridspace = 2
        minY_lat  = 36.92774439000435
        maxY_lat  = 36.94243577424581
        minY_long = 140.88055920975404
        maxY_long = 140.89562764965743
        name = 'Onahama_port2'
        showname = 'port2'
        type = 'area'
    port_list = [port1, port2]

class Shimokita_bay:
    gridspace = 1
    minY_lat  = 41.00
    maxY_lat  = 41.60
    minY_long = 141.00
    maxY_long = 141.70
    name = 'Shimokita'
    type = 'bay'
    port_list = []

class Kisarazu_bay:
    gridspace = 2
    minY_lat  = 35.30
    maxY_lat  = 35.48
    minY_long = 139.88
    maxY_long = 140.10
    name = 'Kisarazu'
    type = 'bay'
    port_list = []

class Hakodate_bay:
    gridspace = 1
    minY_lat  = 41.60
    maxY_lat  = 41.95
    minY_long = 140.40
    maxY_long = 141.00
    name = 'Hakodate'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 41.780
        maxY_lat  = 41.815
        minY_long = 140.675
        maxY_long = 140.710
        name = 'Hakodate_port1'
        showname = 'port1'
        type = 'area'
    class port1AB:
        gridspace = 3
        minY_lat  = 41.800
        maxY_lat  = 41.815
        minY_long = 140.690
        maxY_long = 140.705
        name = 'Hakodate_port1AB'
        showname = 'port1AB'
        type = 'port'
    port_list = [port1, port1AB]

class Kansai_bay:
    gridspace = 2
    minY_lat  = 34.35
    maxY_lat  = 34.50
    minY_long = 135.10
    maxY_long = 135.30
    name = 'Kansai'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.38
        maxY_lat  = 34.43
        minY_long = 135.2
        maxY_long = 135.25
        name = 'Kansai_port1'
        showname = 'port1'
        type = 'area'
    class port1ABC:
        gridspace = 3
        minY_lat  = 34.415
        maxY_lat  = 34.422
        minY_long = 135.235
        maxY_long = 135.241
        name = 'Kansai_port1ABC'
        showname = 'port1ABC'
        type = 'port'
    class port1A:
        gridspace = 4
        minY_lat  = 34.4192
        maxY_lat  = 34.42
        minY_long = 135.2393
        maxY_long = 135.2398
        name = 'Kansai_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat  = 34.4185
        maxY_lat  = 34.419
        minY_long = 135.238
        maxY_long = 135.2386
        name = 'Kansai_port1B'
        showname = 'port1B'
        type = 'port'
    class port1C:
        gridspace = 4
        minY_lat  = 34.4178
        maxY_lat  = 34.4182
        minY_long = 135.237
        maxY_long = 135.2375
        name = 'Kansai_port1C'
        showname = 'port1C'
        type = 'port'
    port_list = [port1, port1ABC, port1A, port1B, port1C]

class Kashima_bay:
    gridspace = 1
    minY_lat  = 35.85
    maxY_lat  = 36.10
    minY_long = 140.55
    maxY_long = 140.95
    name = 'Kashima'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 35.90643
        maxY_lat  = 35.92794
        minY_long = 140.67275
        maxY_long = 140.69263
        name = 'Kashima_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Kamogawa_bay:
    gridspace = 1
    minY_lat  = 34.85
    maxY_lat  = 35.15
    minY_long = 139.75
    maxY_long = 140.25
    name = 'Kamogawa'
    type = 'bay'
    port_list = []

class Aomori_bay:
    gridspace = 1
    minY_lat  = 40.80
    maxY_lat  = 41.30
    minY_long = 140.55
    maxY_long = 141.00
    name = 'Aomori'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 40.80
        maxY_lat  = 40.85
        minY_long = 140.70
        maxY_long = 140.75
        name = 'Aomori_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 3
        minY_lat  = 40.82930356945765
        maxY_lat  = 40.84186570469273
        minY_long = 140.72374118824524
        maxY_long = 140.7467540098557
        name = 'Aomori_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1, port1A]

class Choshi_bay:
    gridspace = 1
    minY_lat  = 35.55
    maxY_lat  = 35.85
    minY_long = 140.75
    maxY_long = 141.10
    name = 'Choshi'
    type = 'bay'
    port_list = []

class Kujukuri_bay:
    gridspace = 1
    minY_lat  = 35.15
    maxY_lat  = 35.65
    minY_long = 140.25
    maxY_long = 140.75
    name = 'Kujukuri'
    type = 'bay'
    port_list = []

class Kanazawa_bay:
    gridspace = 1
    minY_lat  = 36.50
    maxY_lat  = 36.75
    minY_long = 136.40
    maxY_long = 136.75
    name = 'Kanazawa'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 36.60
        maxY_lat  = 36.64
        minY_long = 136.59
        maxY_long = 136.62
        name = 'Kanazawa_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 2
        minY_lat  = 36.612254382881886
        maxY_lat  = 36.62295900258185
        minY_long = 136.6035433697668
        maxY_long = 136.61650598059282
        name = 'Kanazawa_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1, port1A]

class Akita_bay:
    gridspace = 1
    minY_lat  = 39.60
    maxY_lat  = 40.00
    minY_long = 139.60
    maxY_long = 140.15
    name = 'Akita'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 39.7
        maxY_lat  = 39.8
        minY_long = 140.00
        maxY_long = 140.10
        name = 'Akita_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 3
        minY_lat  = 39.7385
        maxY_lat  = 39.7395
        minY_long = 140.0675
        maxY_long = 140.0685
        name = 'Akita_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1, port1A]

class Hannan_bay:
    gridspace = 2
    minY_lat  = 34.35
    maxY_lat  = 34.50
    minY_long = 135.30
    maxY_long = 135.45
    name = 'Hannan'
    type = 'bay'
    port_list = []

class Akashi_bay:
    gridspace = 2
    minY_lat  = 34.55
    maxY_lat  = 34.70
    minY_long = 134.90
    maxY_long = 135.10
    name = 'Akashi'
    type = 'bay'
    port_list = []

class Kamaishi_bay:
    gridspace = 2
    minY_lat  = 39.15
    maxY_lat  = 39.40
    minY_long = 141.80
    maxY_long = 142.10
    name = 'Kamaishi'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 39.23
        maxY_lat  = 39.28
        minY_long = 141.88
        maxY_long = 141.94
        name = 'Kamaishi_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 2
        minY_lat  = 39.26127184060795
        maxY_lat  = 39.26691884670419
        minY_long = 141.89416496697652
        maxY_long = 141.90365401768085
        name = 'Kamaishi_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1, port1A]

class Erimo_bay:
    gridspace = 1
    minY_lat  = 41.80
    maxY_lat  = 42.40
    minY_long = 142.80
    maxY_long = 143.50
    name = 'Erimo'
    type = 'bay'
    port_list = []

class Shimizu_bay:
    gridspace = 1
    minY_lat  = 34.95
    maxY_lat  = 35.15
    minY_long = 138.40
    maxY_long = 138.80
    name = 'Shimizu'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 35.01
        maxY_lat  = 35.05
        minY_long = 138.49
        maxY_long = 138.53
        name = 'Shimizu_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 35.02485989100493
        maxY_lat  = 35.03321261976359
        minY_long = 138.49491173163125
        maxY_long = 138.500348748081
        name = 'Shimizu_port1A'
        showname = 'port1A'
        type = 'portA'
    port_list = [port1, port1A]

class Wakayama_bay:
    gridspace = 1
    minY_lat  = 34.05
    maxY_lat  = 34.35
    minY_long = 134.95
    maxY_long = 135.20
    name = 'Wakayama'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.18
        maxY_lat  = 34.26
        minY_long = 135.08
        maxY_long = 135.16
        name = 'Wakayama_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Kanmon_bay:
    gridspace = 2
    minY_lat  = 33.85
    maxY_lat  = 34.05
    minY_long = 130.80
    maxY_long = 131.05
    name = 'Kanmon'
    type = 'bay'
    port_list = []

class Takamatsu_bay:
    gridspace = 2
    minY_lat  = 34.25
    maxY_lat  = 34.45
    minY_long = 133.95
    maxY_long = 134.20
    name = 'Takamatsu'
    type = 'bay'
    port_list = []

class Tomakomai_bay:
    gridspace = 1
    minY_lat  = 42.40
    maxY_lat  = 42.75
    minY_long = 141.40
    maxY_long = 141.90
    name = 'Tomakomai'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 42.629987273043646
        maxY_lat  = 42.63432904403484
        minY_long = 141.63363163043712
        maxY_long = 141.64124490503954
        name = 'Tomakomai_port1'
        showname = 'port1'
        type = 'area'
    class port2:
        gridspace = 2
        minY_lat  = 42.63593969946338
        maxY_lat  = 42.64210882225329
        minY_long = 141.6441761042783
        maxY_long = 141.65639688709695
        name = 'Tomakomai_port2'
        showname = 'port2'
        type = 'area'
    class port3:
        gridspace = 2
        minY_lat  = 42.64073098695714
        maxY_lat  = 42.65018555648543
        minY_long = 141.66424566024207
        maxY_long = 141.67692345479355
        name = 'Tomakomai_port3'
        showname = 'port3'
        type = 'area'
    port_list = [port1, port2, port3]

class Shimoda_bay:
    gridspace = 1
    minY_lat  = 34.55
    maxY_lat  = 34.80
    minY_long = 138.75
    maxY_long = 139.10
    name = 'Shimoda'
    type = 'bay'
    port_list = []

class Mizushima_bay:
    gridspace = 2
    minY_lat  = 34.45
    maxY_lat  = 34.60
    minY_long = 133.55
    maxY_long = 133.85
    name = 'Mizushima'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.49
        maxY_lat  = 34.53
        minY_long = 133.65
        maxY_long = 133.69
        name = 'Mizushima_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 34.51658
        maxY_lat  = 34.51728
        minY_long = 133.67634
        maxY_long = 133.67719
        name = 'Mizushima_port1A'
        showname = 'port1A'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat  = 34.49
        maxY_lat  = 34.53
        minY_long = 133.72
        maxY_long = 133.76
        name = 'Mizushima_port2'
        showname = 'port2'
        type = 'area'
    class port2A:
        gridspace = 4
        minY_lat  = 34.52063
        maxY_lat  = 34.52133
        minY_long = 133.73685
        maxY_long = 133.73772
        name = 'Mizushima_port2A'
        showname = 'port2A'
        type = 'port'
    port_list = [port1A, port1, port2A, port2]

class Hitachi_bay:
    gridspace = 1
    minY_lat  = 36.10
    maxY_lat  = 36.75
    minY_long = 140.50
    maxY_long = 141.00
    name = 'Hitachi'
    type = 'bay'
    port_list = []

class Ishinomaki_bay:
    gridspace = 2
    minY_lat  = 38.30
    maxY_lat  = 38.50
    minY_long = 141.15
    maxY_long = 141.45
    name = 'Ishinomaki'
    type = 'bay'
    port_list = []

class Chita_bay:
    gridspace = 2
    minY_lat  = 34.70
    maxY_lat  = 34.95
    minY_long = 136.80
    maxY_long = 136.95
    name = 'Chita'
    type = 'bay'
    port_list = []

class Onomichi_bay:
    gridspace = 1
    minY_lat  = 34.30
    maxY_lat  = 34.45
    minY_long = 133.00
    maxY_long = 133.30
    name = 'Onomichi'
    type = 'bay'
    port_list = []

class Takehara_bay:
    gridspace = 2
    minY_lat  = 34.20
    maxY_lat  = 34.40
    minY_long = 132.80
    maxY_long = 133.00
    name = 'Takehara'
    type = 'bay'
    port_list = []

class Otaru_bay:
    gridspace = 1
    minY_lat  = 43.05
    maxY_lat  = 43.40
    minY_long = 140.85
    maxY_long = 141.50
    name = 'Otaru'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 43.204668577446846
        maxY_lat  = 43.21848477582703
        minY_long = 141.2922890993554
        maxY_long = 141.30491261829317
        name = 'Otaru_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Noshiro_bay:
    gridspace = 1
    minY_lat  = 40.00
    maxY_lat  = 40.40
    minY_long = 139.80
    maxY_long = 140.10
    name = 'Noshiro'
    type = 'bay'
    port_list = []

class Yokohama_bay:
    gridspace = 1
    minY_lat  = 35.38
    maxY_lat  = 35.55
    minY_long = 139.55
    maxY_long = 139.88
    name = 'Yokohama'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 35.42
        maxY_lat  = 35.46
        minY_long = 139.66
        maxY_long = 139.70
        name = 'Yokohama_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 35.43730
        maxY_lat  = 35.43800
        minY_long = 139.67885
        maxY_long = 139.67975
        name = 'Yokohama_port1A'
        showname = 'port1A'
        type = 'port'
    class port1B:
        gridspace = 4
        minY_lat  = 35.44152
        maxY_lat  = 35.44222
        minY_long = 139.68470
        maxY_long = 139.68560
        name = 'Yokohama_port1B'
        showname = 'port1B'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat  = 35.51232505277379
        maxY_lat  = 35.52785164590041
        minY_long = 139.75943501337363
        maxY_long = 139.77092194097114
        name = 'Yokohama_port2'
        showname = 'port2'
        type = 'area'
    class port3:
        gridspace = 2
        minY_lat  = 35.52295713048563
        maxY_lat  = 35.535861605145385
        minY_long = 139.78828693113627
        maxY_long = 139.8037097620349
        name = 'Yokohama_port3'
        showname = 'port3'
        type = 'area'
    port_list = [port1A, port1B, port1, port2, port3]

class Kinkasan_bay:
    gridspace = 1
    minY_lat  = 38.10
    maxY_lat  = 38.30
    minY_long = 141.15
    maxY_long = 141.80
    name = 'Kinkasan'
    type = 'bay'
    port_list = []

class Matsumae_bay:
    gridspace = 1
    minY_lat  = 41.30
    maxY_lat  = 41.60
    minY_long = 139.90
    maxY_long = 140.40
    name = 'Matsumae'
    type = 'bay'
    port_list = []

class Futaba_bay:
    gridspace = 1
    minY_lat  = 37.10
    maxY_lat  = 37.55
    minY_long = 140.95
    maxY_long = 141.40
    name = 'Futaba'
    type = 'bay'
    port_list = []

class Esashi_bay:
    gridspace = 1
    minY_lat  = 41.75
    maxY_lat  = 42.10
    minY_long = 139.80
    maxY_long = 140.20
    name = 'Esashi'
    type = 'bay'
    port_list = []

class Izuoshima_bay:
    gridspace = 1
    minY_lat  = 34.60
    maxY_lat  = 35.10
    minY_long = 139.10
    maxY_long = 139.55
    name = 'Izuoshima'
    type = 'bay'
    port_list = []

class Shirahama_bay:
    gridspace = 2
    minY_lat  = 33.60
    maxY_lat  = 33.85
    minY_long = 135.25
    maxY_long = 135.50
    name = 'Shirahama'
    type = 'bay'
    port_list = []

class Miyako_bay:
    gridspace = 1
    minY_lat  = 39.40
    maxY_lat  = 39.90
    minY_long = 141.90
    maxY_long = 142.30
    name = 'Miyako'
    type = 'bay'
    port_list = []

class Kure_bay:
    gridspace = 1
    minY_lat  = 34.05
    maxY_lat  = 34.35
    minY_long = 132.35
    maxY_long = 132.70
    name = 'Kure'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.20
        maxY_lat  = 34.24
        minY_long = 132.59
        maxY_long = 132.63
        name = 'Kure_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 34.22573
        maxY_lat  = 34.22643
        minY_long = 132.61563
        maxY_long = 132.61650
        name = 'Kure_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1A, port1]

class Kobe_bay:
    gridspace = 2
    minY_lat  = 34.62
    maxY_lat  = 34.75
    minY_long = 135.10
    maxY_long = 135.35
    name = 'Kobe'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.65
        maxY_lat  = 34.69
        minY_long = 135.17
        maxY_long = 135.21
        name = 'Kobe_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Senzaki_bay:
    gridspace = 2
    minY_lat  = 34.30
    maxY_lat  = 34.50
    minY_long = 130.90
    maxY_long = 131.20
    name = 'Senzaki'
    type = 'bay'
    port_list = []

class Tokyo_bay:
    gridspace = 2
    minY_lat  = 35.55
    maxY_lat  = 35.70
    minY_long = 139.70
    maxY_long = 139.88
    name = 'Tokyo'
    type = 'bay'
    port_list = []

class Kushimoto_bay:
    gridspace = 1
    minY_lat  = 33.35
    maxY_lat  = 33.60
    minY_long = 135.60
    maxY_long = 135.95
    name = 'Kushimoto'
    type = 'bay'
    port_list = []

class Hamada_bay:
    gridspace = 1
    minY_lat  = 34.80
    maxY_lat  = 35.10
    minY_long = 131.90
    maxY_long = 132.30
    name = 'Hamada'
    type = 'bay'
    port_list = []

class Soma_bay:
    gridspace = 1
    minY_lat  = 37.55
    maxY_lat  = 38.05
    minY_long = 140.85
    maxY_long = 141.30
    name = 'Soma'
    type = 'bay'
    port_list = []

class Kushiro_bay:
    gridspace = 1
    minY_lat  = 42.80
    maxY_lat  = 43.10
    minY_long = 144.10
    maxY_long = 144.60
    name = 'Kushiro'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 42.9801230495347
        maxY_lat  = 43.004954970497074
        minY_long = 144.31096543382466
        maxY_long = 144.3606627330762
        name = 'Kushiro_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Owase_bay:
    gridspace = 1
    minY_lat  = 33.85
    maxY_lat  = 34.15
    minY_long = 136.10
    maxY_long = 136.45
    name = 'Owase'
    type = 'bay'
    port_list = []

class Oita_bay:
    gridspace = 1
    minY_lat  = 33.20
    maxY_lat  = 33.40
    minY_long = 131.40
    maxY_long = 131.80
    name = 'Oita'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 33.2481359964862
        maxY_lat  = 33.257379485163725
        minY_long = 131.59774081210267
        maxY_long = 131.6082112459101
        name = 'Oita_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Omaezaki_bay:
    gridspace = 1
    minY_lat  = 34.45
    maxY_lat  = 34.75
    minY_long = 137.85
    maxY_long = 138.30
    name = 'Omaezaki'
    type = 'bay'
    port_list = []

class Fukuyama_bay:
    gridspace = 2
    minY_lat  = 34.30
    maxY_lat  = 34.50
    minY_long = 133.30
    maxY_long = 133.55
    name = 'Fukuyama'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.44
        maxY_lat  = 34.48
        minY_long = 133.43
        maxY_long = 133.47
        name = 'Fukuyama_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 34.47708
        maxY_lat  = 34.47778
        minY_long = 133.45380
        maxY_long = 133.45467
        name = 'Fukuyama_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1A, port1]

class Naoetsu_bay:
    gridspace = 1
    minY_lat  = 37.10
    maxY_lat  = 37.30
    minY_long = 138.10
    maxY_long = 138.40
    name = 'Naoetsu'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 37.1868302181826
        maxY_lat  = 37.20062364813376
        minY_long = 138.25272512631042
        maxY_long = 138.26652340201468
        name = 'Naoetsu_port1'
        showname = 'port1'
        type = 'area'
    port_list = [port1]

class Izumo_bay:
    gridspace = 1
    minY_lat  = 35.30
    maxY_lat  = 35.55
    minY_long = 132.55
    maxY_long = 132.90
    name = 'Izumo'
    type = 'bay'
    port_list = []

class Awaji_bay:
    gridspace = 1
    minY_lat  = 34.30
    maxY_lat  = 34.65
    minY_long = 134.50
    maxY_long = 134.90
    name = 'Awaji'
    type = 'bay'
    port_list = []

class Yokosuka_bay:
    gridspace = 1
    minY_lat  = 35.15
    maxY_lat  = 35.38
    minY_long = 139.55
    maxY_long = 139.88
    name = 'Yokosuka'
    type = 'bay'
    port_list = []

class Misawa_bay:
    gridspace = 1
    minY_lat  = 40.65
    maxY_lat  = 41.00
    minY_long = 141.35
    maxY_long = 141.70
    name = 'Misawa'
    type = 'bay'
    port_list = []

class Naruto_bay:
    gridspace = 1
    minY_lat  = 33.95
    maxY_lat  = 34.30
    minY_long = 134.50
    maxY_long = 134.80
    name = 'Naruto'
    type = 'bay'
    port_list = []

class Ube_bay:
    gridspace = 1
    minY_lat  = 33.80
    maxY_lat  = 34.00
    minY_long = 131.05
    maxY_long = 131.50
    name = 'Ube'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 33.91
        maxY_lat  = 33.95
        minY_long = 131.18
        maxY_long = 131.26
        name = 'Ube_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 2
        minY_lat  = 33.93077487345477
        maxY_lat  = 33.937611045491515
        minY_long = 131.18302705165547
        maxY_long = 131.18844404754978
        name = 'Ube_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1, port1A]

class Ofunato_bay:
    gridspace = 1
    minY_lat  = 39.00
    maxY_lat  = 39.15
    minY_long = 141.65
    maxY_long = 142.00
    name = 'Ofunato'
    type = 'bay'
    port_list = []

class Sendai_bay:
    gridspace = 1
    minY_lat  = 38.05
    maxY_lat  = 38.40
    minY_long = 140.85
    maxY_long = 141.15
    name = 'Sendai'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 38.24
        maxY_lat  = 38.28
        minY_long = 141.01
        maxY_long = 141.045
        name = 'Sendai_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 38.26768
        maxY_lat  = 38.26838
        minY_long = 141.02175
        maxY_long = 141.02265
        name = 'Sendai_port1A'
        showname = 'port1A'
        type = 'port'
    port_list = [port1A, port1]

class Kesennuma_bay:
    gridspace = 1
    minY_lat  = 38.70
    maxY_lat  = 39.00
    minY_long = 141.45
    maxY_long = 141.90
    name = 'Kesennuma'
    type = 'bay'
    port_list = []

class Himeji_bay:
    gridspace = 1
    minY_lat  = 34.65
    maxY_lat  = 34.85
    minY_long = 134.35
    maxY_long = 134.80
    name = 'Himeji'
    type = 'bay'
    class port1:
        gridspace = 2
        minY_lat  = 34.75
        maxY_lat  = 34.79
        minY_long = 134.45
        maxY_long = 134.49
        name = 'Himeji_port1'
        showname = 'port1'
        type = 'area'
    class port1A:
        gridspace = 4
        minY_lat  = 34.77897
        maxY_lat  = 34.77967
        minY_long = 134.46925
        maxY_long = 134.47011
        name = 'Himeji_port1A'
        showname = 'port1A'
        type = 'port'
    class port2:
        gridspace = 2
        minY_lat  = 34.75
        maxY_lat  = 34.79
        minY_long = 134.58
        maxY_long = 134.62
        name = 'Himeji_port2'
        showname = 'port2'
        type = 'area'
    class port2A:
        gridspace = 4
        minY_lat  = 34.78087
        maxY_lat  = 34.78157
        minY_long = 134.60239
        maxY_long = 134.60325
        name = 'Himeji_port2A'
        showname = 'port2A'
        type = 'port'
    port_list = [port1A, port1, port2A, port2]

class Kashiwazaki_bay:
    gridspace = 2
    minY_lat  = 37.30
    maxY_lat  = 37.50
    minY_long = 138.40
    maxY_long = 138.70
    name = 'Kashiwazaki'
    type = 'bay'
    port_list = []

class Matsuyama_bay:
    gridspace = 1
    minY_lat  = 33.70
    maxY_lat  = 34.00
    minY_long = 132.40
    maxY_long = 132.75
    name = 'Matsuyama'
    type = 'bay'
    port_list = []

class Yaizu_bay:
    gridspace = 2
    minY_lat  = 34.75
    maxY_lat  = 34.95
    minY_long = 138.25
    maxY_long = 138.45
    name = 'Yaizu'
    type = 'bay'
    port_list = []

class Toba_bay:
    gridspace = 2
    minY_lat  = 34.40
    maxY_lat  = 34.60
    minY_long = 136.75
    maxY_long = 137.00
    name = 'Toba'
    type = 'bay'
    port_list = []

class Kuji_bay:
    gridspace = 1
    minY_lat  = 39.90
    maxY_lat  = 40.40
    minY_long = 141.70
    maxY_long = 142.10
    name = 'Kuji'
    type = 'bay'
    port_list = []

class Hamamatsu_bay:
    gridspace = 1
    minY_lat  = 34.55
    maxY_lat  = 34.75
    minY_long = 137.40
    maxY_long = 137.85
    name = 'Hamamatsu'
    type = 'bay'
    port_list = []

class Setana_bay:
    gridspace = 1
    minY_lat  = 42.30
    maxY_lat  = 42.60
    minY_long = 139.60
    maxY_long = 140.10
    name = 'Setana'
    type = 'bay'
    port_list = []

class Imabari_bay:
    gridspace = 2
    minY_lat  = 34.00
    maxY_lat  = 34.20
    minY_long = 132.90
    maxY_long = 133.15
    name = 'Imabari'
    type = 'bay'
    port_list = []

class Shikokuchuo_bay:
    gridspace = 1
    minY_lat  = 33.95
    maxY_lat  = 34.20
    minY_long = 133.40
    maxY_long = 133.75
    name = 'Shikokuchuo'
    type = 'bay'
    port_list = []

class Okushiri_bay:
    gridspace = 1
    minY_lat  = 41.95
    maxY_lat  = 42.30
    minY_long = 139.30
    maxY_long = 139.70
    name = 'Okushiri'
    type = 'bay'
    port_list = []

class Sakaiminato_bay:
    gridspace = 1
    minY_lat  = 35.40
    maxY_lat  = 35.65
    minY_long = 133.10
    maxY_long = 133.45
    name = 'Sakaiminato'
    type = 'bay'
    port_list = []

class Mikawa_bay:
    gridspace = 1
    minY_lat  = 34.60
    maxY_lat  = 34.85
    minY_long = 136.95
    maxY_long = 137.35
    name = 'Mikawa'
    type = 'bay'
    port_list = []

class Hagi_bay:
    gridspace = 1
    minY_lat  = 34.35
    maxY_lat  = 34.60
    minY_long = 131.20
    maxY_long = 131.60
    name = 'Hagi'
    type = 'bay'
    port_list = []

class Shodoshima_bay:
    gridspace = 1
    minY_lat  = 34.40
    maxY_lat  = 34.65
    minY_long = 134.20
    maxY_long = 134.50
    name = 'Shodoshima'
    type = 'bay'
    port_list = []

class Kagoshima_bay:
    gridspace = 1
    minY_lat  = 31.20
    maxY_lat  = 31.75
    minY_long = 130.40
    maxY_long = 130.85
    name = 'Kagoshima'
    type = 'bay'
    port_list = []

class Osumi_bay:
    gridspace = 1
    minY_lat  = 30.80
    maxY_lat  = 31.20
    minY_long = 130.60
    maxY_long = 131.20
    name = 'Osumi'
    type = 'bay'
    port_list = []

class Nagoya_bay:
    gridspace = 2
    minY_lat  = 34.95
    maxY_lat  = 35.10
    minY_long = 136.75
    maxY_long = 136.95
    name = 'Nagoya'
    type = 'bay'
    port_list = []

class Niigata_bay:
    gridspace = 1
    minY_lat  = 37.80
    maxY_lat  = 38.10
    minY_long = 138.90
    maxY_long = 139.40
    name = 'Niigata'
    type = 'bay'
    port_list = []

class Ajigasawa_bay:
    gridspace = 1
    minY_lat  = 40.70
    maxY_lat  = 41.30
    minY_long = 139.80
    maxY_long = 140.40
    name = 'Ajigasawa'
    type = 'bay'
    port_list = []

BAY_LIST = [
    Chiba_bay, Sakai_bay, Yokkaichi_bay, Sakaide_bay, Okayama_bay, Hachinohe_bay,
    Onahama_bay, Shimokita_bay, Kisarazu_bay, Hakodate_bay, Kansai_bay, Kashima_bay,
    Kamogawa_bay, Aomori_bay, Choshi_bay, Kujukuri_bay, Kanazawa_bay, Akita_bay,
    Hannan_bay, Akashi_bay, Kamaishi_bay, Erimo_bay, Shimizu_bay, Wakayama_bay,
    Kanmon_bay, Takamatsu_bay, Tomakomai_bay, Shimoda_bay, Mizushima_bay, Hitachi_bay,
    Ishinomaki_bay, Chita_bay, Onomichi_bay, Takehara_bay, Otaru_bay, Noshiro_bay,
    Yokohama_bay, Kinkasan_bay, Matsumae_bay, Futaba_bay, Esashi_bay, Izuoshima_bay,
    Shirahama_bay, Miyako_bay, Kure_bay, Kobe_bay, Senzaki_bay, Tokyo_bay,
    Kushimoto_bay, Hamada_bay, Soma_bay, Kushiro_bay, Owase_bay, Oita_bay,
    Omaezaki_bay, Fukuyama_bay, Naoetsu_bay, Izumo_bay, Awaji_bay, Yokosuka_bay,
    Misawa_bay, Naruto_bay, Ube_bay, Ofunato_bay, Sendai_bay, Kesennuma_bay,
    Himeji_bay, Kashiwazaki_bay, Matsuyama_bay, Yaizu_bay, Toba_bay, Kuji_bay,
    Hamamatsu_bay, Setana_bay, Imabari_bay, Shikokuchuo_bay, Okushiri_bay, Sakaiminato_bay,
    Mikawa_bay, Hagi_bay, Shodoshima_bay, Kagoshima_bay, Osumi_bay, Nagoya_bay,
    Niigata_bay, Ajigasawa_bay,
]

AREA_LIST = [v for bay in BAY_LIST for v in vars(bay).values() if isinstance(v, type) and getattr(v, "type", "") == "area"]
PORT_LIST = [v for bay in BAY_LIST for v in vars(bay).values() if isinstance(v, type) and getattr(v, "type", "") == "port"]
