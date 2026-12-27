"""Whose face it is: shapes from faces.py with their strength (1 = as strong as the source has it). age: 0 young .. 1 old, also for the skin (person.mark)."""
WHO = dict(
    npc_amos_tilley={"age": .85, "old-man": .75, "head-square": .5, "nose-volume-incr": .8, "nose-scale-horiz-incr": .6, "eye-bag-incr": 1.0, "ear-scale-incr": .6, "mouth-angles-down": .4, "eyebrows-trans-down": .3},
    npc_silas_penhallow={"age": .45, "old-man": .30, "head-oval": .6, "head-fat-decr": .8, "nose-hump-incr": 1.0, "nose-scale-vert-incr": .7, "cheek-volume-decr": .8, "chin-width-decr": .8, "mouth-scale-horiz-decr": .4, "eyebrows-angle-up": .3},
    npc_ozias_pell={"age": .55, "old-man": .45, "head-round": .7, "head-fat-incr": .75, "neck-double-incr": .9, "nose-volume-incr": .7, "nose-point-up": .6, "cheek-volume-incr": .6, "ear-lobe-incr": .6},
    npc_dutch_calloway={"age": .40, "old-man": .30, "head-square": .8, "head-fat-incr": .55, "chin-width-incr": .9, "chin-prominent-incr": .4, "nose-scale-horiz-incr": .8, "nose-hump-incr": .7, "eyebrows-trans-down": .4, "eyebrows-trans-forward": .2, "mouth-scale-horiz-incr": .5},
    npc_townsfolk_male={"age": .70, "old-man": .65, "head-triangular": .7, "head-fat-decr": .9, "cheek-volume-decr": .7, "nose-scale-depth-incr": .5, "nose-point-down": .3, "cheek-bones-incr": .6, "ear-wing-incr": .6, "mouth-angles-down": .5},
    npc_townsfolk_female={"age": .65, "old-woman": .70, "head-round": .9, "head-fat-incr": .8, "cheek-volume-incr": .6, "nose-volume-incr": .5, "nose-point-up": .5, "mouth-angles-down": .6, "eye-bag-incr": .8},
    npc_delphine_rook={"age": .95, "old-woman": 1.05, "head-triangular": .4, "head-fat-decr": .6, "nose-hump-incr": .9, "nose-point-down": .35, "chin-prominent-incr": .3, "cheek-volume-decr": .7, "mouth-upperlip-volume-decr": .9, "mouth-laugh-lines-out": .8},
    npc_constance_wainwright={"age": .60, "old-woman": .55, "head-oval": 1.0, "head-fat-decr": 1.1, "cheek-volume-decr": .8, "nose-hump-incr": .7, "cheek-bones-incr": .7, "nose-scale-vert-incr": .6, "chin-prominent-incr": .25, "mouth-upperlip-volume-decr": .8, "eyebrows-angle-up": .4, "mouth-scale-horiz-incr": .5},
    npc_winifred_oakes={"age": .20, "old-woman": .12, "head-round": .8, "cheek-volume-incr": .5, "nose-scale-vert-decr": .5, "nose-point-up": .6, "nose-scale-horiz-incr": .5, "chin-height-decr": .4, "mouth-scale-horiz-incr": .8},
    npc_adelaide_voss={"age": .35, "old-woman": .25, "head-square": .9, "chin-width-incr": .7, "cheek-bones-incr": .6, "nose-scale-depth-incr": .5, "nose-curve-convex": .6, "eyebrows-trans-down": .3, "mouth-angles-down": .4, "mouth-scale-horiz-incr": .7},
    npc_ruth_ingersoll={"age": .15, "old-woman": .05, "head-diamond": .4, "head-fat-decr": .5, "cheek-bones-incr": .8, "nose-scale-horiz-decr": .5, "chin-width-decr": .8, "mouth-lowerlip-volume-incr": .6, "eye-bag-incr": .6},
    npc_ada_thessaly={"age": 0, "child": 1.45, "nose-point-up": .5, "cheek-volume-incr": .9, "chin-height-decr": .7, "nose-scale-vert-decr": .9, "nose-scale-horiz-decr": .3, "head-round": .3},
    enemy_congregation_gunman={"age": .45, "old-man": .35, "head-rectangular": .4, "head-fat-decr": .8, "nose-scale-depth-incr": .4, "nose-hump-incr": .8, "cheek-volume-decr": .9, "eyebrows-trans-down": .4},
    enemy_hearer={"age": .50, "old-man": .45, "head-oval": .8, "head-fat-decr": .9, "cheek-volume-decr": 1.0, "ear-scale-incr": .7, "ear-wing-incr": .5, "eye-bag-incr": 1.0},
    enemy_grey_husk={"age": .80, "old-man": .80, "head-fat-decr": 1.2, "cheek-volume-decr": 1.2, "cheek-bones-incr": .7, "nose-scale-depth-decr": .4},
    enemy_named_nell_greeley={"age": .35, "old-woman": .30, "head-oval": .5, "head-fat-decr": .9, "cheek-volume-decr": .9, "nose-scale-vert-incr": .4, "eye-bag-incr": 1.2, "mouth-angles-down": .7},
    enemy_elite_lantern_deacon={"age": .70, "old-man": .60, "head-fat-incr": .9, "neck-double-incr": 1.0, "head-square": .4, "nose-volume-incr": .8, "mouth-angles-down": .8, "eyebrows-trans-down": .4},
    enemy_boss_tide_bishop={"age": 1.0, "old-man": 1.05, "head-triangular": .4, "head-fat-decr": 1.0, "cheek-volume-decr": 1.0, "nose-scale-depth-incr": .5, "nose-point-down": .4, "mouth-upperlip-volume-decr": 1.0, "ear-lobe-incr": .8},
    enemy_mini_orchard_father={"age": .75, "old-man": .65, "head-rectangular": .5, "chin-width-incr": .5, "nose-volume-incr": .7, "ear-scale-incr": .6, "eyebrows-trans-down": .4},
    enemy_brine_spitter={"age": .60, "old-woman": .60, "head-fat-incr": .9, "head-round": .5, "mouth-angles-down": 1.0, "eye-bag-incr": 1.2, "eyebrows-trans-down": .4, "mouth-upperlip-volume-decr": .9},
    enemy_elite_wreck_captain={"age": .70, "old-man": .6, "head-square": .6, "chin-width-incr": .5, "nose-volume-incr": .9, "eyebrows-trans-forward": .25},
    enemy_tidebound_dockhand={"age": .45, "old-man": .35, "head-square": .5, "nose-hump-incr": .9, "nose-scale-horiz-incr": .7, "cheek-volume-decr": .6},
    gunfighter={"age": .55, "old-man": .45, "head-rectangular": .5, "head-fat-decr": .8, "cheek-volume-decr": .7, "nose-hump-incr": .8, "nose-point-down": .3, "cheek-bones-incr": .5},
    zealot={"age": .45, "old-man": .35, "head-square": .7, "chin-width-incr": .7, "nose-scale-horiz-incr": 1.0, "nose-scale-depth-decr": .5, "eyebrows-trans-forward": .3, "eyebrows-trans-down": .4})
for _k, _w in WHO.items():  # townspeople are seen side by side: what is their own is laid on more strongly
    if _k.startswith("npc_") and "ada" not in _k: WHO[_k] = {n: (v if n == "age" or n.startswith("old-") else round(min(v * 1.35, 1.35), 3)) for n, v in _w.items()}
