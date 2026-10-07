import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
import tifffile
import random
import time
from PIL import Image


# ============================================================
# PARAMETRES UTILISATEUR
# ============================================================

# csv_folder = Path(
#     "/Volumes/LISST_Holo_hd/03_Processed data/20250730/Size distributions"
# )

# tiff_folder = Path(
#     "/Volumes/LISST_Holo_hd/03_Processed data/20250730/Reconstructed images"
# )

##added 7/10/2026 by Takenouchi
base_folder = Path(__file__).resolve().parent.parent
date = "20260915" #change date

csv_folder = (
    base_folder / "03_Processed data" / date / "Size distributions"
)

tiff_folder = (
    base_folder / "03_Processed data" / date / "Reconstructed images"
)

# taille du montage final
montage_size = 1000     # pixels

# nombre de particules voulues
n_particles = 5000


# pixel size LISST-Holo
pixel_size = 4.4        # µm/pixel


# filtre ECD
min_ECD = 10
max_ECD = 300


# filtre DF
min_DF = 1.0
max_DF = 2.5

min_DF3D = 1.80
max_DF3D = 2.6

# espace entre particules
gap = 2


# normalisation intensité
normalise = True


# --- NOUVEAU : facteur d'agrandissement visuel des particules ---
# 1 = taille réelle (souvent trop petit à l'écran)
# 2 ou 3 = particules 2x/3x plus grandes dans le montage
particle_scale = 3



# ============================================================
# LISTE DES FICHIERS
# ============================================================

csv_files = sorted(
    csv_folder.glob("*pstat.csv")
)


print(
    "Nombre de fichiers CSV :",
    len(csv_files)
)


if len(csv_files) == 0:
    raise Exception(
        "Aucun fichier pstat.csv trouvé"
    )



# ============================================================
# FONCTION : trouver le TIFF associé
# ============================================================

def find_tiff(csv_file):

    base = csv_file.stem.replace(
        "-pstat",
        ""
    )

    candidates = list(
        tiff_folder.glob(
            base + "*mon.tiff*"
        )
    )

    if len(candidates) == 0:
        return None

    return candidates[0]



# ============================================================
# CHARGEMENT DES CSV
# ============================================================

csv_database = []


for csv_file in csv_files:

    tiff_file = find_tiff(
        csv_file
    )


    if tiff_file is None:
        continue


    df = pd.read_csv(
        csv_file
    )


    img = tifffile.imread(tiff_file)

    if img.ndim == 3:
        img = np.mean(img, axis=2).astype(np.uint8)


    csv_database.append(
        {
            "csv": csv_file,
            "tiff": tiff_file,
            "table": df,
            "image": img
        }
    )


print(
    "Fichiers utilisables :",
    len(csv_database)
)



# ============================================================
# FONCTION CALCUL DF
# ============================================================

def calculate_DF(row):

    area = row["Area"]
    perimeter = row["Perimeter"]


    if area <= 0 or perimeter <= 0:
        return np.nan


    DF = (
        2 *
        np.log(perimeter)
        /
        np.log(area)
    )


    return DF

# ============================================================
# FONCTION CALCUL DF3D
# ============================================================

def calculate_DF3D(DF):

    if np.isnan(DF):
        return np.nan

    DF3D = (
        -1.628 * DF
        + 4.6
    )

    return DF3D

# ============================================================
# FONCTION EXTRACTION PARTICULE
# ============================================================

def extract_particle(
        image,
        row,
        padding=3
):

    bbox = str(
        row["BoundingBox"]
    )


    values = (
        bbox
        .replace("[","")
        .replace("]","")
        .replace(","," ")
        .split()
    )


    if len(values) != 4:
        return None


    x,y,w,h = map(
        float,
        values
    )


    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)



    x1 = max(0, x-padding)
    y1 = max(0, y-padding)

    x2 = min(image.shape[1], x+w+padding)
    y2 = min(image.shape[0], y+h+padding)


    particle = image[y1:y2, x1:x2]


    if particle.size == 0:
        return None


    return particle


# ============================================================
# CONSTRUCTION DE LA LISTE DE TOUTES LES PARTICULES VALIDES
# ============================================================

def build_particle_list():

    particles = []

    for dataset in csv_database:

        table = dataset["table"]
        image = dataset["image"]

        for _, row in table.iterrows():

            ECD = row["EquivDiameter"]

            if ECD < min_ECD or ECD > max_ECD:
                continue

            DF = calculate_DF(row)

            if np.isnan(DF):
                continue

            if DF < min_DF or DF > max_DF:
                continue

            DF3D = calculate_DF3D(DF)

            if DF3D < min_DF3D or DF3D > max_DF3D:
                continue

            particle = extract_particle(image, row)

            if particle is None:
                continue

            particle = particle.astype(float)

            if normalise:
                particle = (
                    particle - particle.min()
                ) / (
                    particle.max() - particle.min() + 1e-12
                )
                particle *= 255

            particles.append({
                "image": particle.astype(np.uint8),
                "ECD": ECD,
                "DF": DF,
                "DF3D": DF3D
            })

    random.shuffle(particles)

    return particles


# ============================================================
# PARTIE 2 : Construction du montage DF vs ECD
# ============================================================


mntdf = np.zeros((montage_size, montage_size), dtype=np.uint8)
immap = np.zeros((montage_size, montage_size), dtype=np.uint8)

placed_particles = []



# ============================================================
# CONVERSION COORDONNEES DF/ECD -> PIXELS DU MONTAGE
# ============================================================

def ecd_to_x(ECD):
    """Position en x (pixels) pour une valeur d'ECD donnée (échelle log)."""
    x_norm = (
        np.log(ECD) - np.log(min_ECD)
    ) / (
        np.log(max_ECD) - np.log(min_ECD)
    )
    return x_norm * (montage_size - 1)


def df3d_to_y(DF3D):
    """Position en y pour DF3D (axe inversé)."""

    y_norm = (
        DF3D - min_DF3D
    ) / (
        max_DF3D - min_DF3D
    )

    y_norm = 1 - y_norm

    return y_norm * (montage_size - 1)

def convert_coordinates(ECD, DF3D):
    x = int(ecd_to_x(ECD))
    y = int(df3d_to_y(DF3D))
    return x, y





# ============================================================
# TEST COLLISION
# ============================================================

def can_place(x, y, particle_shape):

    h, w = particle_shape

    x1 = x
    x2 = x + w
    y1 = y
    y2 = y + h

    if x1 < 0 or y1 < 0:
        return False

    if x2 >= montage_size or y2 >= montage_size:
        return False

    zone = immap[y1:y2, x1:x2]

    if np.any(zone):
        return False

    return True



# ============================================================
# AJOUT PARTICULE DANS LE MONTAGE
# ============================================================

def add_particle(x, y, particle):

    h, w = particle.shape

    mntdf[y:y+h, x:x+w] = np.maximum(
        mntdf[y:y+h, x:x+w],
        particle
    )

    immap[y:y+h, x:x+w] = 1



# ============================================================
# BOUCLE PRINCIPALE
# ============================================================
# Construction de la liste des particules
particle_list = build_particle_list()

print(f"{len(particle_list)} particules valides trouvées.")

if len(particle_list) == 0:
    raise ValueError("Aucune particule ne satisfait les critères.")

# On ne peut pas placer plus de particules que disponibles
n_particles = min(n_particles, len(particle_list))

start = time.time()

attempts = 0
accepted = 0


for p in particle_list[:n_particles]:


    attempts += 1

    if attempts > n_particles * 1000:
        print("Impossible de remplir davantage")
        break


    img = p["image"]

    # --- agrandissement de la particule (affichage uniquement) ---
    if particle_scale != 1:
        img_pil = Image.fromarray(img)
        new_w = max(1, int(img_pil.width * particle_scale))
        new_h = max(1, int(img_pil.height * particle_scale))
        img_pil = img_pil.resize((new_w, new_h), Image.Resampling.LANCZOS)
        img = np.array(img_pil)

    h, w = img.shape

    xc, yc = convert_coordinates(
        p["ECD"],
        p["DF3D"]
    )

    placed = False

    for _ in range(50):

        dx = random.randint(-50, 50)
        dy = random.randint(-50, 50)

        x = xc + dx - w // 2
        y = yc + dy - h // 2

        if can_place(x, y, img.shape):

            add_particle(x, y, img)

            placed_particles.append({
                "ECD": p["ECD"],
                "DF": p["DF"],
                "DF3D": p["DF3D"],
                "x": x,
                "y": y,
                "w": w,
                "h": h
            })

            accepted += 1
            placed = True
            break

    if accepted % 100 == 0 and accepted > 0:
        print("Particules placées :", accepted)


print("----------------------")
print("Placement terminé")
print("Particules finales :", accepted)
print("Essais :", attempts)
print("Temps :", round(time.time()-start, 1), "s")
print("----------------------")



# ============================================================
# PARTIE 3 : AFFICHAGE FINAL AVEC AXES DF / ECD
# ============================================================

# valeurs "rondes" affichées sur l'axe des ECD (échelle log)
ecd_ticks = [v for v in [10, 20, 50, 100, 200, 300] if min_ECD <= v <= max_ECD]

# valeurs affichées sur l'axe des DF
df3d_ticks = np.arange(1.8, 2.6, 0.1)

fig, ax = plt.subplots(figsize=(10, 8))

# fond blanc
background = np.ones_like(mntdf) * 255

# on garde les particules exactement identiques
display_img = background.copy()

mask = mntdf > 0
display_img[mask] = mntdf[mask]


ax.imshow(
    display_img,
    cmap="gray",
    origin="upper",
    interpolation="bicubic",
    vmin=0,
    vmax=255
)

# ticks + labels de l'axe X (ECD, log)
x_positions = [ecd_to_x(v) for v in ecd_ticks]
ax.set_xticks(x_positions)
ax.set_xticklabels([str(v) for v in ecd_ticks])
ax.set_xlabel("ECD (µm)")

# ticks + labels de l'axe Y (DF)
y_positions = [
    df3d_to_y(v)
    for v in df3d_ticks
]

ax.set_yticks(y_positions)
ax.set_yticklabels(
    [f"{v:.2f}" for v in df3d_ticks]
)

ax.set_ylabel("DF3D")

ax.set_title("DF3D vs ECD")

ax.grid(False)

plt.tight_layout()
# output_folder = Path(
#     "/Users/ines/Documents/EPFL/MA4/LIMNC/Result_plot_particles"
# )
# output_folder.mkdir(parents=True, exist_ok=True)
## changed 7/10/2026 by Takenouchi
output_folder = (
    base_folder / "04_Data analysis" / "Result_plot_particles"
)

output_folder.mkdir(parents=True, exist_ok=True)
plt.savefig(
    output_folder / f"{date}_ParticlevsDF.png",
    dpi=200
)
plt.show()
