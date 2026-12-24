"""Concept sheets: designs, turnaround, details.  python concept.py designs turnaround"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
import sheets as S, ink
from sheets import text, title, paper, CON, W, INK, RED, font
GREY = (90, 84, 76); FIG = os.path.join(S.REPO, "hero", "work", "fig")


def sil(im, path, xy, h):
    a = Image.open(path).convert("L"); a = a.point(lambda v: 255 if v > 120 else int(v)); a = a.resize((int(a.width * h / a.height), h), Image.LANCZOS); return S.multiply(im, Image.merge("RGB", (a, a, a)), xy)


def block(d, x, y, head, body, width, size=25):
    y = text(d, (x, y), head, size + 1, "b", RED); return text(d, (x, y + 2), body, size, "", width=width) + 16


D = [("bound", "hero_lucid", "Design A. Bound", "She wears the covers of the book, and the book wears the sleeve she cut off", "02_design_bound.png", [
        ("Idea", "She has bound herself like a book, to keep what she read from getting out. The two have traded: she took its covers, it got her sleeve and the skin of one arm."),
        ("From the game camera", "An open book on a narrow spine. Long on her left, cut off at the hip on her right, all the weight on one side, one pale arm."),
        ("First read", "The right forearm. It is the only large pale shape, it stands away from the coat, and it is the part that moves."),
        ("Risk", "The boards could hide the face from the side. So they open forty degrees to the front and stop at the crown of the head."),
        ("Decision", "Chosen. The only one of the twelve whose outline tells what happened without any colour.")]),
     ("slung", "v_slung", "Design B. Slung", "The arm no longer bears cloth, so the coat only hangs from her shoulders", "03_design_slung.png", [
        ("Idea", "She cannot get the arm into a sleeve any more. She throws the greatcoat over and keeps it closed with her good hand."),
        ("From the game camera", "A bell with a high collar. Strong as long as she stands still."),
        ("Weakness", "The cloth covers the arm, and the arm is what the player has to see. Every cast would push the hand through the coat. And a cloak on somebody who does magic is what everybody expects."),
        ("What stayed", "Something has to stand up behind the head, or the figure ends at the shoulders when seen from above."),
        ("Decision", "Not chosen.")]),
     ("gown", "v_gown", "Design C. Gown", "The university asked her to leave. It forgot to ask for the gown", "04_design_gown.png", [
        ("Idea", "The doctoral gown, still in one piece except for the right sleeve. The most dignified of the three."),
        ("From the game camera", "A dark triangle with one wide sleeve. Calm, slow, a little like a priest."),
        ("Weakness", "It says what she was, not what happened to her. The book is luggage here. In a fight, wide hems and wide sleeves only get in the way."),
        ("What stayed", "The oxblood of the lining. It moved to the covers of the book."),
        ("Decision", "Not chosen.")])]


def designs():
    for n, fig, head, sub, out, T in D:
        w, h = 2400, 1640; im = paper(w, h, 3); im = ink.lay(im, f"{W}/ink_{n}_25", (-60, 150), 1.03, shadow=(455, 1530, 360, 34), crease=.55); im = ink.lay(im, f"{W}/ink_{n}_205", (620, 150), 1.03, shadow=(1130, 1530, 360, 34), crease=.55)
        d = ImageDraw.Draw(im); title(d, w, head, sub); x, y = 1650, 190
        for a, b in T: y = block(d, x, y, a, b, 690)
        hh = 380; yy = 1190
        for k, q in enumerate("abc"): im = sil(im, f"{W}/sil_{fig}_{q}.png", (x - 20 + k * 235, yy), hh)
        d = ImageDraw.Draw(im); [text(d, (x + 98 + k * 235, yy + hh + 6), t, 21, "i", GREY, "ma") for k, t in enumerate(("front", "game camera", "back"))]
        im.save(os.path.join(CON, out)); print(out, im.size)


def proj(p, yaw, pitch=4, dist=8, fov=14.6, c=(0, 0, .96), H=1400, asp=.72):
    y, q = np.radians(yaw), np.radians(pitch); c = np.array(c); o = c + dist * np.array([np.sin(y) * np.cos(q), -np.cos(y) * np.cos(q), np.sin(q)]); fw = (c - o) / dist; rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); v = np.asarray(p) - o; f = H / 2 / np.tan(np.radians(fov / 2)); z = v @ fw
    return np.array([H * asp / 2 + f * (v @ rt) / z, H / 2 - f * (v @ up) / z])


NOTES = [("Covers", "calf over oak board, marbled paper inside. She cut them off because a book without covers cannot be closed, and what cannot be closed cannot be opened"),
         ("Broken board", "she fell on it. The break shows the wood"),
         ("Right eye", "the lid hangs and the pupil is small. The nerve runs up from that arm"),
         ("Greatcoat", "her brother's, US Army 1918. Two sizes too wide, dyed black in a bathtub, olive wherever the dye did not reach"),
         ("Officer's strap", "pawn shop. Carries the book, and the shoulder that has lost its sleeve"),
         ("Sleeve garter", "brass, from the reading room. Keeps linen off the skin that is left"),
         ("Vellum", "from four fingers above the elbow down. Ruled, pricked at the edges, three holes with the Hue behind them. She has stitched the rims so they do not run"),
         ("Nib", "nail and tip of the index finger have split like a pen. Ink that does not wash off"),
         ("Cut front", "coat front and sleeve taken off with bookbinder's shears. The cloth went to the book"),
         ("Lead hem", "type from the university press, sewn into the long side. It hangs straight in wind"),
         ("Odd lace", "binder's cord. The other boot still has its own"),
         ("Laced back", "the coat was cut for a man. She opened the seam and laced it over five cords, like the spine of a book"),
         ("Girdle book", "the block wrapped in her sleeve, gathered, whipped with cord, hung in a frog on the belt. The cuff still has its buttons"),
         ("Pages", "damp has swollen the fore edge. Slips mark the places she must not read again"),
         ("Reading room chain", "cut from the desk. The book is not chained so that nobody steals it"),
         ("Handling glove", "left hand only. The right one is folded in her breast pocket and does not fit any more")]
CALL = {0: [("boardL", 1, (130, -60)), ("brow", 3, (-190, -30)), ("cross", 5, (-300, -60)), ("garter", 6, (-90, -70)), ("hole", 7, (-120, -10)), ("nib", 8, (-60, 90)), ("flap", 9, (-170, 60)), ("hem", 10, (150, 40)), ("lace", 11, (-130, -20)), ("glove", 16, (150, -110)), ("chain", 15, (-330, 130))],
        90: [("cuff", 4, (-210, -60)), ("pages", 14, (-170, 50)), ("wrap", 13, (190, 30)), ("hemB", 10, (120, 30))],
        180: [("boardR", 2, (150, -50)), ("spine", 1, (-240, -70)), ("lacing", 12, (260, 40)), ("tail", 9, (120, 60)), ("cuff", 4, (-110, -90))],
        270: [("rsleeve", 6, (150, -40)), ("hole", 7, (190, 60)), ("cut", 9, (-160, 40)), ("lace", 11, (150, 0))]}


def turnaround():
    w, h = 3600, 2230; im = paper(w, h, 5); A = np.load(os.path.join(FIG, "hero_lucid_anchors.npz")); sc = 1.03; y0 = 160; xs = [-20, 800, 1690, 2560]
    d = ImageDraw.Draw(im); title(d, w, "Occult Scholar: turnaround", "Lucid stage. 1.86 m in boots, 52 years old. Lines every 25 cm")
    for z in np.arange(0, 2.01, .25):
        y = y0 + sc * proj((0, 0, z), 0)[1]; d.line((60, y, w - 60, y), fill=(188, 180, 164), width=2 if abs(z % 1) < .01 else 1); text(d, (w - 58, y - 24), f"{int(round(z * 100))}", 18, "", (140, 132, 118), "ra")
    for x, yaw in zip(xs, (0, 90, 180, 270)): im = ink.lay(im, f"{W}/ink_bound_{yaw}", (x, y0), sc, shadow=(x + 520, y0 + sc * proj((0, 0, 0), 0)[1] - 6, 330, 30), crease=.55)
    d = ImageDraw.Draw(im); F = font(27, "b")
    for x, yaw in zip(xs, (0, 90, 180, 270)):
        for k, n, o in CALL[yaw]:
            p = proj(A[k], yaw) * sc + [x, y0]; q = p + np.array(o); d.line((*p, *q), fill=RED, width=2); d.ellipse((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), fill=RED); d.ellipse((q[0] - 21, q[1] - 21, q[0] + 21, q[1] + 21), fill=(230, 224, 210), outline=RED, width=2); d.text((q[0], q[1] - 1), str(n), font=F, fill=RED, anchor="mm")
    cw = (w - 120) / 4; y1 = y0 + int(sc * 1400) + 30
    for c in range(4):
        y = y1
        for k in range(c * 4, c * 4 + 4): a, b = NOTES[k]; text(d, (60 + c * cw, y), f"{k + 1}", 27, "b", RED); text(d, (105 + c * cw, y), a, 26, "b"); y = text(d, (105 + c * cw, y + 34), b, 23, "", GREY, width=cw - 90) + 14
    im.save(os.path.join(CON, "05_turnaround.png")); print("turnaround", im.size)


STAGE = [("luc", "lucid", "-28", 1.0, "Lucid", "the closed book", [
            ("Outline", "narrow and upright, weight on her left"), ("Arm", "held away from the coat, stitched holes, a few points of the Hue"), ("Covers", "stand still behind her head"), ("Book", "wrapped, chained, on the belt"), ("Face", "tired, polite, awake")]),
         ("fray", "fray", "-28", 1.0, "Fraying", "the binding comes loose", [
            ("Outline", "a diagonal. The arm goes first and she follows it"), ("Arm", "stitches torn, holes grow together. Her own handwriting shows through from inside, mirrored"), ("Covers", "the broken board has slipped, two cords of the back are open"), ("Book", "swollen, leaves working loose"), ("Face", "head falls to one side, eyes stay on the hand")]),
         ("lost", "lost", "-22", 1.0, "Lost", "the open book", [
            ("Outline", "wide and off the heels. Two open books, one of them is her"), ("Arm", "written full. The skin opens in leaves along the bone, and the forearm bends a second time where muscle has grown to pull it"), ("Covers", "lie flat open on her shoulders, the coat has split along its spine"), ("Book", "reads itself. The chain that held it now holds her"), ("Face", "calm. That is the worst part")])]
PLAN = [("One mesh", "All three stages use the same body, coat and textures. Two shape sets are stored on the mesh: holes that merge (fraying), and the long forearm with its second bend (lost). The forearm already has the loops for it."),
        ("Extra bones", "A second forearm bone, a hinge for each board, a sling for the book, and separate left and right bones for the back of the coat, so it can tilt, slip and split without a new model."),
        ("Extra masks", "One texture holds the mirrored writing, the opened holes and the glow. The skin material blends it in from 0 to 1 with sanity, so nothing pops."),
        ("Parts that swap", "Lacing tight, loose or pulled out. Folio shut or open. Leaves along the arm and loose pages are cards that are only there in the last stage: about 6,000 triangles more."),
        ("Clips", "Each stage gets its own idle and walk. Casts and strikes stay the same and are layered on top.")]


def stages():
    w, h = 3600, 2350; im = paper(w, h, 7); d = ImageDraw.Draw(im); title(d, w, "Occult Scholar: three stages of sanity", "Read from posture and outline first, from skin second. From the game camera a player must know the stage without an icon"); cw = (w - 120) / 3; H0 = 1400
    for k, (n, fig, yaw, sc, a, b, T) in enumerate(STAGE):
        p = f"{W}/ink_{n}_{yaw}"; wh = Image.open(p + "_c.png").size; fov, cz = (16.6, 1.05) if n == "lost" else (14.6, .96); sq = .90 if n == "lost" else 1.0; s2 = sq * np.tan(np.radians(fov / 2)) / np.tan(np.radians(14.6 / 2)) * H0 / wh[1] * .92; gy = 1540; q = proj((0, 0, 0), 0, 4, 8, fov, (0, 0, cz), wh[1], wh[0] / wh[1]) * s2; x = int(60 + cw * k + cw / 2 - wh[0] * s2 / 2); im = ink.lay(im, p, (x - (70 if n == "lost" else 0), int(gy - q[1])), s2, shadow=(int(60 + cw * (k + .5)) - (70 if n == "lost" else 0), gy + 4, 330 if n != "lost" else 200, 30), crease=.55)
        d = ImageDraw.Draw(im); X = int(60 + cw * k); text(d, (X, 176), a, 40, "b", RED); text(d, (X + d.textlength(a, font=font(40, "b")) + 18, 188), b, 28, "i", GREY); y = 1620
        for t, v in T: text(d, (X, y), t, 25, "b"); y = text(d, (X + 120, y), v, 25, "", width=cw - 480) + 8
        g = f"{W}/inkg_{fig}_-45"; im = ink.lay(im, g, (int(X + cw - 390), 1600), .42, crease=.3, line=.8); d = ImageDraw.Draw(im); text(d, (X + cw - 200, 1945), "game camera", 21, "i", GREY, "ma")
    y0 = 2040; d.line((60, y0, w - 60, y0), fill=INK, width=2); text(d, (60, y0 + 18), "How fraying and lost will be built", 32, "b"); c5 = (w - 120) / 5
    for k, (a, b) in enumerate(PLAN): text(d, (60 + c5 * k, y0 + 76), a, 26, "b", RED); text(d, (60 + c5 * k, y0 + 112), b, 23, "", width=c5 - 50)
    im.save(os.path.join(CON, "07_sanity_stages.png")); print("stages", im.size)


CLS = {"gun": ("c_gun", ("ink_gun_-28", "ink_gun_200"), "inkc_gun_-30", "Gunfighter", "The steel that was cut out of his side is now part of his gun", "08_gunfighter.png", [
            ("The exchange", "In a barn near Montfaucon in 1918 Captain Whitcombe dug a piece of German steel out of his side. He kept it in a tobacco tin for years, then had it forged into the hammer of his revolver. Since the night on the train the old wound is open again."),
            ("Shape", "A wedge: hat and shoulders wide, everything below runs to a point. Hem and gun barrel aim at the ground like the hands of a clock."),
            ("From the game camera", "The wide brim, with a bite out of it on his left. Nobody else in the game wears a brim."),
            ("First read, second read", "The bone grip on the right hip. Then the laced wound under the open coat, on the side the hat is burned."),
            ("One event, one side", "Brim, ear, cheek and flank were taken by the same shell. All on his left, so he keeps his right side forward."),
            ("Why no holster", "The gun hangs from a stud in a slotted plate and swings up on the pin. A holster would rub on the hammer, and the hammer does not like it."),
            ("Rounds", "Nine on the belt. They come out of the box already marked with signs he never scratched there.")],
            [("Waxed duster", "#4D3B29"), ("Hat, waistcoat", "#2E2F31"), ("Trousers", "#2C2D2E"), ("Shirt, grip", "#B5A888"), ("Gun iron", "#3A3632"), ("Brass", "#8A7440")]),
       "zealot": ("c_zealot", ("ink_zea_28", "ink_zea_205"), "inkc_zea_62", "Brawler / Zealot", "He gave the collar back, and got his breath from somewhere else", "09_zealot.png", [
            ("The exchange", "He studied for the priesthood under Father Crane, broke his vows and boxed for money in South Boston. He swam the harbour every summer as a boy, and the water remembers him. It gave him breath. It did not say what for."),
            ("Shape", "A bollard: one block from the ears to the knees, feet planted wide. No points anywhere, he is what the points break on."),
            ("From the game camera", "A bare skull inside a wide wool collar, and two pale fists."),
            ("First read, second read", "The wrapped forearms. Then the side of the neck, when he turns his head: four slits that open when he breathes in."),
            ("The pale ring", "The collar of the seminary kept the sun off his neck. The slits opened exactly there."),
            ("Altar linen", "from St. Brendan's, where he served at fifteen. Torn along the thread and wound from the elbow to the knuckles, the way a boxer tapes. The lace hem still hangs from the right arm."),
            ("Chain", "of the sanctuary lamp, round the left fist. He was the one who had to keep that lamp burning.")],
            [("Pea coat", "#2A3037"), ("Oiled canvas", "#33302C"), ("Jersey", "#7D745F"), ("Altar linen", "#B5A888"), ("Chain, old blood", "#5B4636"), ("Skin", "#A08370")])}


def classes():
    for n, (fig, (p0, p1), pc, head, sub, out, T, SW) in CLS.items():
        w, h = 2800, 1760; im = paper(w, h, 11); x0 = 330; im = ink.lay(im, f"{W}/{p0}", (x0, 150), 1.03, shadow=(x0 + 620, 1535, 380, 34), crease=.55); im = ink.lay(im, f"{W}/{p1}", (x0 + 690, 150), 1.03, shadow=(x0 + 1310, 1535, 380, 34), crease=.55)
        d = ImageDraw.Draw(im); title(d, w, head, sub + ". Silhouette and colour only, no model yet"); y = 170
        for q, t in (("a", "front"), ("d", "side"), ("c", "back"), ("b", "game camera")): im = sil(im, f"{W}/sil_{fig}_{q}.png", (60, y), 350); d = ImageDraw.Draw(im); text(d, (330, y + 300), t, 21, "i", GREY); y += 362
        x, y = 2010, 180
        for a, b in T: y = block(d, x, y, a, b, 730, 23) - 4
        cl, ca = ink.ink(f"{W}/{pc}"); q = Image.fromarray((np.dstack([cl, np.ones(ca.shape)])[..., :3] * ca[..., None] * 255 + np.array(S.PAPER) * .93 * (1 - ca[..., None])).astype(np.uint8)); hh = 1535 - int(y) - 20; hh = min(hh, 560); q = q.resize((int(q.width * hh / q.height), hh), Image.LANCZOS); im.paste(q, (x, int(y) + 10)); d = ImageDraw.Draw(im); d.rectangle((x, int(y) + 10, x + q.width, int(y) + 10 + hh), outline=INK, width=2)
        sw = 215; r = np.random.default_rng(5)
        for k, (a, c) in enumerate(SW + [("The Hue", None)]):
            X = 480 + k * (sw + 12); g = r.normal(0, 1, (64, sw)); v = np.linspace(1.12, .86, 64)[:, None] * (1 + .04 * g)
            rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)])[None, None] * v[..., None] if c else S.hue(np.linspace(0, 1, sw))[None] * 255 * v[..., None]
            im.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (X, 1592)); d = ImageDraw.Draw(im); text(d, (X, 1662), a, 21, "b"); text(d, (X, 1688), c or "only in the wound" if n != "zealot" else (c or "only in the slits"), 19, "", GREY)
        im.save(os.path.join(CON, out)); print(out, im.size)


DET = [("inkc_face_14", "Face", "Second read. The right lid hangs, the pupil under it is small. She set the nose herself. The stubs of the pages she cut out are still in the spine behind her neck."),
       ("inkc_arm_-28", "Forearm", "First read. Her skin has become vellum: no redness, no veins, ruled lines, pricked edges. Holes open where parchment opens when it is stretched, and she sews the rims so they do not run."),
       ("inkc_book_42", "Girdle book", "Carried the way monks carried them, hung from the belt by its own wrapping. The wrapping is her sleeve. The cuff on top still has its two buttons."),
       ("inkc_back_172", "Covers and back", "Whip stitch holds the boards to what is left of the coat collar. Below it five cords and a lace: the coat is bound the way the book was.")]


def details():
    w, h = 3600, 1500; im = paper(w, h, 13); d = ImageDraw.Draw(im); title(d, w, "Occult Scholar: details", "The four places where the idea has to hold when the camera is close"); cw = (w - 120) / 4
    for k, (p, a, b) in enumerate(DET):
        c, al = ink.ink(f"{W}/{p}", crease=.75); q = c * al[..., None] + np.array(S.PAPER) / 255 * .93 * (1 - al[..., None]); q = Image.fromarray((q * 255).astype(np.uint8)); W1 = int(cw - 30); q = q.resize((W1, int(q.height * W1 / q.width)), Image.LANCZOS); x = int(60 + k * cw); im.paste(q, (x, 180)); d = ImageDraw.Draw(im); d.rectangle((x, 180, x + W1, 180 + q.height), outline=INK, width=2); y = 180 + q.height + 24; text(d, (x, y), a, 32, "b", RED); text(d, (x, y + 44), b, 25, "", width=W1)
    im.save(os.path.join(CON, "06_details.png")); print("details", im.size)


BOD = [("scholar", "The narrow one", "1.83 m. First drawn for the Occult Scholar", [
            ("Build", "A long upright stroke. Narrow shoulders, long shins and forearms, nothing on her that is not needed. The right arm is longer and thinner than the left."),
            ("Stands", "very straight, head pushed forward as if over a desk. The right arm hangs away from her, because it hurts to be touched."),
            ("Walks", "in long steps on a narrow line. Head level, no bounce, the changed hand leads and the other arm keeps still.")]),
       ("gun", "The wedge", "1.88 m. First drawn for the Gunfighter", [
            ("Build", "The tallest. Wide shoulders, narrow hips, long legs. Everything runs to a point at the floor."),
            ("Stands", "with the weight on the right leg and the left foot out. He keeps the wounded left side turned away."),
            ("Walks", "loose, from the hips, shoulders swinging against them. The left leg comes round a little late. The right hand never swings far.")]),
       ("zealot", "The block", "1.64 m as he stands. First drawn for the Zealot", [
            ("Build", "As wide as a door and a head shorter. Neck, shoulders and upper arms are one mass, forearms and fists too big for him."),
            ("Stands", "low, knees bent, feet wider than the shoulders. He waits for the ground to move, like a man on a deck."),
            ("Walks", "from side to side. Short wide steps, the whole trunk goes with each foot, fists in front of the thighs.")])]


def shape(im, prefix, xy, h):
    """The figure of an ink pass as solid black."""
    a = Image.open(prefix + "_c.png").convert("RGBA").split()[3]; a = a.resize((int(a.width * h / a.height), h), Image.LANCZOS).point(lambda v: 255 - v); return S.multiply(im, Image.merge("RGB", (a, a, a)), xy)


def bodies():
    """Three bodies in the same plain clothes and in the same coat: told apart by build and walk alone, whatever their class."""
    w, h = 3500, 2560; im = paper(w, h, 17); d = ImageDraw.Draw(im); title(d, w, "Three bodies, one wardrobe", "The player picks a body and keeps it: height, build and walk stay the same all game. Class and clothes are separate choices, and any of these three can wear any of it"); cw = (w - 120) / 3; sc = .76; pm = 1400 / (2 * 8 * np.tan(np.radians(7.3))) * sc; g0 = 1230  # pixels per metre, ground line
    top = int(g0 - (1400 * sc / 2 + .96 * pm)); fx = lambda k: int(60 + k * cw)
    for m in (.5, 1.0, 1.5, 1.8):
        y = g0 - m * pm; [d.line((fx(k), y, fx(k) + 610, y), fill=(178, 170, 154), width=2) for k in range(3)]; text(d, (64, y - 26), f"{m:.1f} m", 20, "i", GREY)
    d.line((60, g0, w - 60, g0), fill=GREY, width=2)
    for k, (c, head, size, T) in enumerate(BOD):
        x = fx(k); fw = int(1400 * .86 * sc); im = ink.lay(im, f"{W}/inkb_{c}_s_-20", (x - 150, top), sc, shadow=(x - 150 + fw // 2, g0 + 6, 300, 26), crease=.5); d = ImageDraw.Draw(im); tx, y = x + 640, 200
        y = text(d, (tx, y), head, 38, "b", RED); y = text(d, (tx, y), size, 25, "i", GREY) + 14
        for a, b in T: y = block(d, tx, y, a, b, int(cw - 670), 24) - 2
    y1 = 1310; d.line((60, y1 - 26, w - 60, y1 - 26), fill=INK, width=2); text(d, (60, y1 - 12), "Walking, same shirt and trousers", 27, "b", RED); hh = 560
    for k, (c, *_r) in enumerate(BOD):
        x = fx(k)
        for q, (p, dx) in enumerate((("w1_-90", -70), ("w2_-90", 270))): im = ink.lay(im, f"{W}/inkb_{c}_{p}", (x + dx, y1 + 10), hh / 900, shadow=(x + dx + hh // 2, y1 + 10 + int(hh * .965), 150, 13), crease=.5)
        im = shape(im, f"{W}/inkb_{c}_wg_45", (x + 690, y1 + 90), 440)
    d = ImageDraw.Draw(im); [text(d, (fx(k) + 690 + 190, y1 + hh - 14), "game camera", 21, "i", GREY, "ma") for k in range(3)]
    y2 = y1 + hh + 50; d.line((60, y2 - 26, w - 60, y2 - 26), fill=INK, width=2); text(d, (60, y2 - 12), "Standing, the same army greatcoat on all three", 27, "b", RED); hh = 560
    for k, (c, *_r) in enumerate(BOD):
        x = fx(k); im = ink.lay(im, f"{W}/inkb_{c}_c_-20", (x - 20, y2 + 10), hh / 1000, shadow=(x - 20 + int(hh * .43), y2 + 10 + int(hh * .965), 170, 13), crease=.5); im = shape(im, f"{W}/inkb_{c}_c_-20", (x + 350, y2 + 20), int(hh * .97)); im = shape(im, f"{W}/inkb_{c}_cg_45", (x + 700, y2 + 90), 440)
    d = ImageDraw.Draw(im); [text(d, (fx(k) + 700 + 190, y2 + hh - 14), "game camera", 21, "i", GREY, "ma") for k in range(3)]
    im.save(os.path.join(CON, "10_class_bodies.png")); print("bodies", im.size)


if __name__ == "__main__":
    for q in sys.argv[1:]: globals()[q]()
