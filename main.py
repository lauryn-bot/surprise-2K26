# =============================================================
#  Sapin de Noël en particules « je t'aime » - 100 % Python
#  Des centaines de « je t'aime » en plusieurs langues tourbillonnent
#  pour former un sapin avec des boules en forme de cœur, puis des
#  0 et des 1 tourbillonnent pour écrire le message.
#  Le code tourne dans le navigateur grâce à PyScript (MicroPython).
# =============================================================
import math
from pyscript import document, window, ffi

# ---------------- À personnaliser ----------------
MESSAGE = "Joyeux premier Noël avec moi mon cœur"
COEUR = "\u2665\ufe0e"          # ♥ version « texte » (prend la couleur choisie)
ETOILE = "\u2726"               # ✦
TEXTE_OUVRIR = "🎁 Touche l'écran pour ouvrir ta surprise"
TEXTE_REVOIR = "Touche l'écran pour revoir ✨"

JE_T_AIME = [
    "je t'aime", "I love you", "te amo", "ti amo", "ich liebe dich", "eu te amo",
    "ik hou van jou", "kocham cię", "te iubesc", "jag älskar dig", "jeg elsker dig",
    "rakastan sinua", "seni seviyorum", "σ' αγαπώ", "я тебя люблю", "я тебе кохаю",
    "أحبك", "دوستت دارم", "愛してる", "我爱你", "사랑해", "ฉันรักคุณ",
    "aku cinta kamu", "mahal kita", "nakupenda", "t'estimo", "maite zaitut",
    "volim te", "miluji tě", "szeretlek", "ég elska þig", "mi amas vin",
]

COULEURS_SAPIN = ["#2d6a4f", "#40916c", "#52b788", "#74c69d", "#95d5b2"]
COULEURS_TRONC = ["#8b5a2b", "#a47148"]
COULEURS_COEURS = ["#ff3366", "#ff6b9d", "#e63946", "#ff8fab"]
COULEUR_ETOILE = "#ffd166"
COULEURS_BINAIRE = ["#ffffff", "#ffc2d9", "#ff8fb8"]

POLICE = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', sans-serif"
POLICE_CODE = "'Courier New', ui-monospace, monospace"
APLAT = 0.8              # le tourbillon est un peu aplati (effet de perspective)

# ---------------- Éléments de la page ----------------
canvas = document.getElementById("scene")
ctx = canvas.getContext("2d")
bloc_indice = document.getElementById("indice")
bloc_chargement = document.getElementById("loader")

DEUX_PI = 2 * math.pi


# ---------------- Petits outils ----------------
def hasard(a=0.0, b=1.0):
    return a + (b - a) * window.Math.random()


def au_hasard(n):
    return int(hasard(0, n)) % n


def borne(x, lo=0.0, hi=1.0):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def douceur(x):
    y = 1 - borne(x)
    return 1 - y * y * y


def police(taille, graisse="600", famille=POLICE):
    return graisse + " " + str(round(taille * 10) / 10) + "px " + famille


def dans_polygone(x, y, sommets):
    dedans = False
    j = len(sommets) - 1
    for i in range(len(sommets)):
        xi, yi = sommets[i]
        xj, yj = sommets[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            dedans = not dedans
        j = i
    return dedans


def bits_du_message():
    """Le message codé en binaire (UTF-8) : ce sont ces 0 et 1 qui l'écrivent."""
    bits = []
    for octet in MESSAGE.encode("utf-8"):
        for k in range(7, -1, -1):
            bits.append("1" if (octet >> k) & 1 else "0")
    return bits


# ---------------- État ----------------
geo = {}
etat = {"lance": False, "debut": 0.0, "dernier": 0.0,
        "sapin": None, "t_sapin": None, "t_msg": None,
        "message": None, "t_fin": None, "indice": False}

# Mots « je t'aime » qui flottent doucement en arrière-plan : [x, y, vitesse, mot, phase]
ambiance = []
for _ in range(16):
    ambiance.append([hasard(), hasard(), hasard(0.01, 0.025), au_hasard(len(JE_T_AIME)), hasard(0, DEUX_PI)])
POLICE_AMBIANCE = police(12, "500")


def particule(texte, tx, ty, centre, depart_min, depart_max, tours_min, tours_max, delai, duree):
    """Une particule part de loin et tourbillonne autour de `centre` jusqu'à (tx, ty)."""
    vcx, vcy = centre
    dx = tx - vcx
    dy = (ty - vcy) / APLAT
    rt = math.sqrt(dx * dx + dy * dy)
    at = math.atan2(dy, dx)
    r0 = geo["diag"] * hasard(depart_min, depart_max)
    a0 = hasard(0, DEUX_PI)
    da = (at - a0) % DEUX_PI
    if da < 0:
        da += DEUX_PI
    da += DEUX_PI * hasard(tours_min, tours_max)
    return (texte, tx, ty, r0, a0, rt, da, delai, duree)


def groupe(pol, couleur, parts, lueur=0, ombre=None):
    return {"police": pol, "couleur": couleur, "parts": parts,
            "lueur": lueur, "ombre": ombre or couleur}


def demi_largeur(r):
    """Demi-largeur du sapin à la hauteur relative r (0 = sommet, 1 = base)."""
    meilleur = 0.0
    for (ra, rb, demi) in geo["etages"]:
        if ra <= r <= rb:
            v = demi * (r - ra) / (rb - ra)
            if v > meilleur:
                meilleur = v
    return meilleur


def remplir_rangee(dispo, largeurs, ecart):
    """Choisit des mots qui tiennent dans la largeur `dispo` -> [(indice, x_centre)]."""
    choix = []
    total = 0.0
    while True:
        reste = dispo - total - (ecart if choix else 0)
        possibles = [i for i in range(len(largeurs)) if largeurs[i] <= reste]
        if not possibles:
            break
        i = possibles[au_hasard(len(possibles))]
        total += largeurs[i] + (ecart if choix else 0)
        choix.append(i)
    res = []
    x = geo["cx"] - total / 2
    for i in choix:
        res.append((i, x + largeurs[i] / 2))
        x += largeurs[i] + ecart
    return res


# ---------------- Construction des formes ----------------
def construire_sapin():
    M, Ht, haut, bas, cx = geo["M"], geo["Ht"], geo["haut"], geo["bas"], geo["cx"]
    centre = geo["centre_sapin"]
    fs = borne(M * 0.056, 8.0, 14.0)
    pol_mots = police(fs)
    geo["police_mots"] = pol_mots
    ctx.font = pol_mots
    largeurs = [ctx.measureText(m).width for m in JE_T_AIME]
    ecart = fs * 0.5
    pas = fs * 1.2

    # Le feuillage : des rangées de « je t'aime » qui épousent la forme du sapin
    verts = [[] for _ in COULEURS_SAPIN]
    y = haut + pas * 0.8
    while y <= bas - pas * 0.2:
        dispo = 2 * demi_largeur((y - haut) / Ht) * 0.98
        for (i, x) in remplir_rangee(dispo, largeurs, ecart):
            verts[au_hasard(len(verts))].append(
                particule(JE_T_AIME[i], x, y, centre, 0.6, 1.0, 0.7, 1.3, hasard(0, 1.6), hasard(2.2, 2.8)))
        y += pas

    # Le tronc
    bruns = [[] for _ in COULEURS_TRONC]
    y = bas + pas * 0.6
    while y <= bas + Ht * 0.13:
        for (i, x) in remplir_rangee(M * 0.34, largeurs, ecart):
            bruns[au_hasard(len(bruns))].append(
                particule(JE_T_AIME[i], x, y, centre, 0.6, 1.0, 0.7, 1.3, hasard(0, 1.0), hasard(2.2, 2.8)))
        y += pas

    # Les boules : des cœurs faits de petits cœurs
    S = M * 0.085
    g = max(3.6, S * 0.4)
    pol_coeur = police(g * 1.55, "700")
    coeurs = [[] for _ in COULEURS_COEURS]
    k = 0
    for (r, nombre) in ((0.28, 1), (0.52, 2), (0.76, 2), (0.95, 2)):
        hw = demi_largeur(r)
        for i in range(nombre):
            decal = -1 + 2 * (i + 0.5) / nombre
            hx = cx + hw * 0.62 * decal
            hy = geo["haut"] + Ht * r
            depart = hasard(1.4, 2.4)
            yy = -1.3
            while yy <= 1.1:
                xx = -1.2
                while xx <= 1.2:
                    v = -yy
                    a = xx * xx + v * v - 1
                    if a * a * a - xx * xx * v * v * v <= 0:      # équation d'un cœur
                        coeurs[k % len(coeurs)].append(
                            particule(COEUR, hx + xx * S, hy + yy * S, centre, 0.6, 1.0, 0.8, 1.4,
                                      depart + hasard(0, 0.5), hasard(2.0, 2.6)))
                    xx += g / S
                yy += g / S
            k += 1

    # L'étoile au sommet
    R = M * 0.13
    sx, sy = cx, haut
    geo["etoile"] = (sx, sy, R)
    sommets = []
    for i in range(10):
        rr = R if i % 2 == 0 else R * 0.45
        ang = -math.pi / 2 + i * math.pi / 5
        sommets.append((sx + rr * math.cos(ang), sy + rr * math.sin(ang)))
    ge = max(3.4, R * 0.2)
    etoile = []
    y = sy - R
    while y <= sy + R:
        x = sx - R
        while x <= sx + R:
            if dans_polygone(x, y, sommets):
                etoile.append(particule(ETOILE, x, y, centre, 0.6, 1.0, 0.8, 1.2, hasard(2.6, 3.0), hasard(2.0, 2.4)))
            x += ge
        y += ge

    groupes = []
    for i, parts in enumerate(verts):
        groupes.append(groupe(pol_mots, COULEURS_SAPIN[i], parts))
    for i, parts in enumerate(bruns):
        groupes.append(groupe(pol_mots, COULEURS_TRONC[i], parts))
    for i, parts in enumerate(coeurs):
        groupes.append(groupe(pol_coeur, COULEURS_COEURS[i], parts, lueur=8))
    groupes.append(groupe(police(ge * 1.5, "700"), COULEUR_ETOILE, etoile, lueur=10))
    return [gr for gr in groupes if gr["parts"]]


def couper_en_lignes(mots, mesure, cible):
    lignes = []
    ligne = ""
    for m in mots:
        essai = m if not ligne else ligne + " " + m
        if ligne and mesure(essai) > cible:
            lignes.append(ligne)
            ligne = m
        else:
            ligne = essai
    if ligne:
        lignes.append(ligne)
    return lignes


def construire_message():
    W, H = geo["W"], geo["H"]
    zone_haut = H * 0.60
    zone_h = H * 0.94 - zone_haut
    masque = document.createElement("canvas")
    mc = masque.getContext("2d")

    # 1) Taille du texte et découpage en lignes pour remplir la zone au mieux
    mc.font = police(100, "900")

    def mesure(s):
        return mc.measureText(s).width

    mots = (MESSAGE + " " + COEUR).split(" ")
    total = mesure(" ".join(mots))
    meilleures, F = [MESSAGE], 0
    for n in (1, 2, 3, 4):
        lignes = couper_en_lignes(mots, mesure, total / n * 1.08)
        larg = max(mesure(l) for l in lignes)
        f = min(0.86 * W * 100 / larg, zone_h / (len(lignes) * 1.12))
        if f > F:
            F, meilleures = f, lignes

    # 2) On dessine le texte en tout petit : chaque pixel = une case de la grille
    pas = max(3.0, F / 13)              # environ 13 chiffres par hauteur de ligne
    while True:
        cols = int(W / pas) + 1
        rangs = int(zone_h / pas) + 1
        masque.width = cols
        masque.height = rangs
        mc.font = police(F / pas, "900")
        mc.textAlign = "center"
        mc.textBaseline = "middle"
        mc.fillStyle = "#ffffff"
        inter = F * 1.12 / pas
        y0 = rangs / 2 - (len(meilleures) - 1) * inter / 2
        for i, l in enumerate(meilleures):
            mc.fillText(l, (W / 2) / pas, y0 + i * inter)
        valeurs = mc.getImageData(0, 0, cols, rangs).data.join(",").split(",")
        points = []
        for yy in range(rangs):
            for xx in range(cols):
                if int(valeurs[(yy * cols + xx) * 4 + 3]) > 110:
                    points.append((xx * pas + pas / 2, zone_haut + yy * pas + pas / 2))
        if len(points) <= 950 or pas > 14:
            break
        pas *= 1.12

    # 3) Chaque point devient un 0 ou un 1 du message codé en binaire
    centre = (W / 2, zone_haut + zone_h / 2)
    bits = bits_du_message()
    roses = [[] for _ in COULEURS_BINAIRE]
    for i, (x, y) in enumerate(points):
        roses[au_hasard(len(roses))].append(
            particule(bits[i % len(bits)], x, y, centre, 0.55, 0.95, 0.8, 1.3, hasard(0, 1.4), hasard(2.2, 2.8)))
    pol = police(pas * 1.35, "700", POLICE_CODE)
    geo["police_code"] = pol
    groupes = [groupe(pol, COULEURS_BINAIRE[i], parts, lueur=6, ombre="#ff4d8d")
               for i, parts in enumerate(roses) if parts]
    return groupes, centre


def choisir_scintillements(groupes, nombre):
    tous = []
    for gr in groupes:
        tous.extend(gr["parts"])
    choix = []
    for _ in range(min(nombre, len(tous))):
        p = tous[au_hasard(len(tous))]
        choix.append((p[0], p[1], p[2], hasard(0, DEUX_PI)))
    return choix


def construire(*_):
    """Calcule toutes les formes en fonction de la taille de l'écran."""
    W = window.innerWidth
    H = window.innerHeight
    dpr = window.devicePixelRatio or 1
    canvas.width = int(W * dpr)
    canvas.height = int(H * dpr)
    canvas.style.width = str(W) + "px"
    canvas.style.height = str(H) + "px"
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

    haut = H * 0.06
    bas = H * 0.50
    Ht = bas - haut
    geo["W"], geo["H"], geo["dpr"] = W, H, dpr
    geo["diag"] = math.sqrt(W * W + H * H)
    geo["haut"], geo["bas"], geo["Ht"] = haut, bas, Ht
    geo["M"] = min(W * 0.40, Ht * 0.48)
    geo["cx"] = W / 2
    geo["centre_sapin"] = (W / 2, haut + Ht * 0.55)
    etages = []
    for i in range(4):
        etages.append((0.20 * i, 0.32 + 0.227 * i, geo["M"] * (0.40 + 0.20 * i)))
    geo["etages"] = etages

    geo["groupes_sapin"] = construire_sapin()
    geo["groupes_message"], geo["centre_message"] = construire_message()
    mots_verts = [gr for gr in geo["groupes_sapin"] if gr["couleur"] in COULEURS_SAPIN]
    geo["scint_sapin"] = choisir_scintillements(mots_verts, 24)
    geo["scint_msg"] = choisir_scintillements(geo["groupes_message"], 36)
    etat["sapin"] = None          # les images « figées » seront recalculées
    etat["message"] = None


# ---------------- Dessin ----------------
def dessiner_ambiance(t, dt):
    W, H = geo["W"], geo["H"]
    ctx.font = POLICE_AMBIANCE
    ctx.fillStyle = "#ffb3cc"
    ctx.globalAlpha = 0.11
    for m in ambiance:
        m[1] -= m[2] * dt
        if m[1] < -0.05:
            m[1] = 1.05
            m[0] = hasard()
        ctx.fillText(JE_T_AIME[m[3]], (m[0] + 0.02 * math.sin(t * 0.6 + m[4])) * W, m[1] * H)
    ctx.globalAlpha = 1


def dessiner_particules(groupes, centre, t):
    """Dessine chaque particule sur sa spirale. Renvoie True quand toutes sont arrivées."""
    vcx, vcy = centre
    tout_arrive = True
    for gr in groupes:
        ctx.font = gr["police"]
        ctx.fillStyle = gr["couleur"]
        for (txt, tx, ty, r0, a0, rt, da, delai, duree) in gr["parts"]:
            p = (t - delai) / duree
            if p <= 0:
                tout_arrive = False
            elif p >= 1:
                ctx.fillText(txt, tx, ty)
            else:
                tout_arrive = False
                q = 1 - p
                e = 1 - q * q * q            # ralentit en arrivant
                r = r0 + (rt - r0) * e
                a = a0 + da * e
                ctx.fillText(txt, vcx + r * math.cos(a), vcy + r * math.sin(a) * APLAT)
    return tout_arrive


def figer(groupes):
    """Une fois la forme terminée, on la dessine une seule fois (avec un halo)
    sur une image cachée : l'animation reste fluide même sur téléphone."""
    dpr = geo["dpr"]
    calque = document.createElement("canvas")
    calque.width = canvas.width
    calque.height = canvas.height
    c = calque.getContext("2d")
    c.setTransform(dpr, 0, 0, dpr, 0, 0)
    c.textAlign = "center"
    c.textBaseline = "middle"
    for gr in groupes:
        c.font = gr["police"]
        c.fillStyle = gr["couleur"]
        c.shadowColor = gr["ombre"]
        c.shadowBlur = gr["lueur"] * dpr
        for part in gr["parts"]:
            c.fillText(part[0], part[1], part[2])
    return calque


def dessiner_scintillements(liste, pol, couleur, t):
    ctx.font = pol
    ctx.fillStyle = couleur
    for (txt, x, y, phase) in liste:
        a = math.sin(t * 1.7 + phase)
        if a > 0.2:
            ctx.globalAlpha = a
            ctx.fillText(txt, x, y)
    ctx.globalAlpha = 1


def dessiner_onde(t, t0, x, y, rayon):
    p = (t - t0) / 1.2
    if p < 0 or p > 1:
        return
    ctx.globalAlpha = (1 - p) * 0.6
    ctx.strokeStyle = "#ffe3ec"
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.arc(x, y, rayon * douceur(p), 0, DEUX_PI)
    ctx.stroke()
    ctx.globalAlpha = 1


def dessiner_halo_etoile(t):
    x, y, R = geo["etoile"]
    halo = ctx.createRadialGradient(x, y, 0, x, y, R * 3)
    halo.addColorStop(0, "rgba(255,225,120,0.55)")
    halo.addColorStop(1, "rgba(255,225,120,0)")
    ctx.globalAlpha = 0.6 + 0.4 * math.sin(t * 2.5)
    ctx.fillStyle = halo
    ctx.beginPath()
    ctx.arc(x, y, R * 3, 0, DEUX_PI)
    ctx.fill()
    ctx.globalAlpha = 1


# ---------------- Boucle d'animation ----------------
def image(ts):
    dt = borne((ts - etat["dernier"]) / 1000, 0.0, 0.05)
    etat["dernier"] = ts
    W, H = geo["W"], geo["H"]
    ctx.clearRect(0, 0, W, H)
    ctx.textAlign = "center"
    ctx.textBaseline = "middle"
    dessiner_ambiance(ts / 1000, dt)

    if etat["lance"]:
        t = max(0.0, (ts - etat["debut"]) / 1000)
        # 1) le sapin se forme
        if etat["sapin"] is None:
            if dessiner_particules(geo["groupes_sapin"], geo["centre_sapin"], t):
                etat["sapin"] = figer(geo["groupes_sapin"])
                if etat["t_sapin"] is None:
                    etat["t_sapin"] = t
                    etat["t_msg"] = t + 0.5
        else:
            dessiner_halo_etoile(t)
            ctx.drawImage(etat["sapin"], 0, 0, W, H)
            dessiner_scintillements(geo["scint_sapin"], geo["police_mots"], "#eafff2", t)
            cx, cy = geo["centre_sapin"]
            dessiner_onde(t, etat["t_sapin"], cx, cy, geo["Ht"] * 0.9)

        # 2) le message en binaire se forme
        if etat["t_msg"] is not None and t >= etat["t_msg"]:
            if etat["message"] is None:
                if dessiner_particules(geo["groupes_message"], geo["centre_message"], t - etat["t_msg"]):
                    etat["message"] = figer(geo["groupes_message"])
                    if etat["t_fin"] is None:
                        etat["t_fin"] = t
            else:
                ctx.drawImage(etat["message"], 0, 0, W, H)
                dessiner_scintillements(geo["scint_msg"], geo["police_code"], "#ffffff", t)
                mx, my = geo["centre_message"]
                dessiner_onde(t, etat["t_fin"], mx, my, W * 0.5)

        if etat["t_fin"] is not None and t >= etat["t_fin"] + 2 and not etat["indice"]:
            etat["indice"] = True
            bloc_indice.textContent = TEXTE_REVOIR
            bloc_indice.classList.add("visible")

    window.requestAnimationFrame(image_proxy)


def toucher(*_):
    if not etat["lance"] or etat["indice"]:
        # 1er toucher : on ouvre le cadeau / à la fin : on rejoue
        etat["lance"] = True
        etat["debut"] = window.performance.now()
        etat["sapin"] = None
        etat["message"] = None
        etat["t_sapin"] = None
        etat["t_msg"] = None
        etat["t_fin"] = None
        etat["indice"] = False
        bloc_chargement.classList.add("cache")
        bloc_indice.classList.remove("visible")


def redimension(*_):
    # On ne recalcule que si la taille change vraiment (pas pour la barre d'adresse mobile)
    if abs(window.innerWidth - geo["W"]) > 2 or abs(window.innerHeight - geo["H"]) > geo["H"] * 0.2:
        construire()


# ---------------- Démarrage ----------------
construire()
image_proxy = ffi.create_proxy(image)
window.addEventListener("resize", ffi.create_proxy(redimension))
window.addEventListener("click", ffi.create_proxy(toucher))
bloc_chargement.textContent = TEXTE_OUVRIR
etat["dernier"] = window.performance.now()
window.requestAnimationFrame(image_proxy)
