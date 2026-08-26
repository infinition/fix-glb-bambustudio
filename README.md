<p align="center">
  <img src=".github/fix-glb-bambustudio.png" alt="fix-glb-bambustudio icon" width="349" height="355" />
</p>

# Fix GLB for Bambu Studio

[English](#english) | [Français](#francais)

---

<a name="english"></a>
## English

**Fix GLB for Bambu Studio** is a lightweight tool for Windows that repairs 3D `.glb` files (from AI generators like Tripo3D, Meshy, Luma, CSM, or `gltfpack`) to make them directly readable and printable in **Bambu Studio**, **Orca Slicer**, and **PrusaSlicer**.

Creator: **infinition**

### What It Fixes

- **`KHR_mesh_quantization`**: Converts quantized `POSITION` data (uint16) into standard float32 meshes.
- **`KHR_texture_transform`**: Bakes UV scale and offset directly into vertex UV attributes.
- **Normalized UV Accessors**: Fixes texture distortion caused by misinterpreted normalized accessors.
- **Duplicate Seam Vertices**: Welds vertices along UV seams to generate watertight 3D printable meshes.
- **Scale Normalization**: Automatically rescales GLB models (meters or arbitrary AI units) into printable millimeter dimensions.
- **Orientation Conversion**: Converts glTF Y-up coordinates to slicer-native Z-up orientation for `.3mf` and `.stl` output.

### 1-Click Installer (SendTo Context Menu)

Run `Install-SendTo.bat` once to set up everything automatically:

1. Creates the installation folder in `%APPDATA%\FixGLBForBambu`.
2. Automatically installs Python (via `winget`) if Python is missing.
3. Automatically installs required dependencies (`trimesh`, `numpy`, `pillow`, `scipy`).
4. Adds **Fix GLB for Bambu Studio** to your Windows Explorer **Send to** menu.

#### How to Use (SendTo)
Right-click any `.glb` file in Windows Explorer -> **Send to** -> **Fix GLB for Bambu Studio**.

### Drag & Drop Usage

Alternatively, drag and drop one or multiple `.glb` files directly onto `Fix-GLB-for-Bambu.bat`.

### Command Line Interface (CLI)

```bash
# Basic conversion (creates out/in_fixed.glb + .3mf + .stl)
python glb2bambu.py model.glb

# In-place conversion with backup
python glb2bambu.py model.glb --inplace

# Custom target height (mm)
python glb2bambu.py model.glb --height 120

# Export specific formats
python glb2bambu.py model.glb --formats 3mf,stl
```

---

<a name="francais"></a>
## Français

**Fix GLB for Bambu Studio** est un outil ultra-leger pour Windows permettant de corriger les fichiers `.glb` (issus de generateurs 3D IA comme Tripo3D, Meshy, Luma, CSM, ou compressés via `gltfpack`) afin de les rendre directement imprimables dans **Bambu Studio**, **Orca Slicer** et **PrusaSlicer**.

Créateur : **infinition**

### Ce que l'outil corrige

- **`KHR_mesh_quantization`** : Déquantifie les coordonnées `POSITION` (uint16 vers float32).
- **`KHR_texture_transform`** : Applique directement l'échelle et l'offset UV dans les coordonnées de maillage.
- **Accessoires UV Normalisés** : Corrige la distorsion de texture causée par les accesseurs mal interprétés.
- **Coutures de Maillages** : Soude les sommets dupliqués aux coutures pour garantir un mesh étanche (watertight).
- **Normalisation d'Échelle** : Recadre automatiquement l'échelle (mètres ou unités IA) vers des dimensions imprimables en millimètres.
- **Conversion d'Orientation** : Convertit le repère Y-up du glTF vers le repère Z-up natif des slicers pour les exports `.3mf` et `.stl`.

### Installation en 1 Clic (Menu Envoyer Vers)

Lancez `Install-SendTo.bat` une fois pour tout installer automatiquement :

1. Crée le dossier d'installation dans `%APPDATA%\FixGLBForBambu`.
2. Détecte et installe automatiquement Python (via `winget`) si Python est absent.
3. Installe automatiquement les dépendances (`trimesh`, `numpy`, `pillow`, `scipy`).
4. Ajoute **Fix GLB for Bambu Studio** au menu **Envoyer vers** (Send to) du clic droit Windows.

#### Utilisation (Envoyer vers)
Faites un clic droit sur n'importe quel fichier `.glb` -> **Envoyer vers** -> **Fix GLB for Bambu Studio**.

### Utilisation Glisser-Déposer

Glissez-déposez un ou plusieurs fichiers `.glb` directement sur l'icône de `Fix-GLB-for-Bambu.bat`.

### Utilisation en Ligne de Commande (CLI)

```bash
# Conversion de base (crée out/modele_fixed.glb + .3mf + .stl)
python glb2bambu.py modele.glb

# Remplacement sur place avec sauvegarde (.bak)
python glb2bambu.py modele.glb --inplace

# Hauteur cible personnalisee en mm
python glb2bambu.py modele.glb --height 120

# Formats de sortie specifiques
python glb2bambu.py modele.glb --formats 3mf,stl
```
