#!/usr/bin/env python3
"""
glb2bambu.py - v1.2
Rend un .glb "gltfpack / quantifie" digeste pour Bambu Studio / Orca / PrusaSlicer.

Ce que ca corrige :
  - KHR_mesh_quantization (POSITION en uint16)  -> dequantification en float32
  - KHR_texture_transform (offset/scale UV)     -> bake directement dans les UV
  - accessors "normalized" mal interpretes      -> renormalisation UV
  - sommets dupliques aux coutures UV           -> weld (mesh watertight, 1 body)
  - echelle glTF arbitraire                     -> autoscale vers une taille imprimable
  - Y-up (convention glTF) -> Z-up (convention slicer) pour STL / 3MF

Usage :
  python3 glb2bambu.py in.glb                       # -> out/in_fixed.glb + .3mf + .stl
  python3 glb2bambu.py in.glb --inplace             # ecrase in.glb (backup .glb.bak)
  python3 glb2bambu.py *.glb --inplace --no-backup
  python3 glb2bambu.py in.glb --height 80           # hauteur cible forcee
  python3 glb2bambu.py in.glb --scale 1000          # 1 unite glTF = 1 m -> mm
  python3 glb2bambu.py in.glb --formats 3mf,stl     # sorties choisies

Codes retour : 0 = tout OK, 1 = au moins un echec.
Deps : pip install trimesh numpy pillow scipy
"""

import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import trimesh

VERSION = "1.1"

# Bornes (en unites du fichier) hors desquelles l'autoscale se declenche.
# Un modele deja exprime en mm tombe typiquement entre 10 et 400.
AUTOSCALE_MIN = 5.0
AUTOSCALE_MAX = 1000.0


# --------------------------------------------------------------------------
# Lecture bas niveau du chunk JSON du GLB (trimesh ne remonte pas les extensions)
# --------------------------------------------------------------------------
def read_glb_json(path: Path) -> dict:
    with open(path, "rb") as f:
        magic, version, _ = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError(f"{path.name} n'est pas un GLB binaire (magic={magic!r})")
        if version != 2:
            raise ValueError(f"glTF version {version} non supportee")
        clen, ctype = struct.unpack("<I4s", f.read(8))
        if ctype.strip() != b"JSON":
            raise ValueError("premier chunk non-JSON, fichier corrompu")
        return json.loads(f.read(clen).decode("utf-8"))


def texture_transform(gltf: dict, material_index: int = 0):
    """offset / scale de KHR_texture_transform sur la baseColorTexture."""
    offset, scale = np.zeros(2), np.ones(2)
    try:
        tex = gltf["materials"][material_index]["pbrMetallicRoughness"]["baseColorTexture"]
        khr = tex.get("extensions", {}).get("KHR_texture_transform")
        if khr:
            offset = np.array(khr.get("offset", [0.0, 0.0]), dtype=np.float64)
            scale = np.array(khr.get("scale", [1.0, 1.0]), dtype=np.float64)
    except (KeyError, IndexError, TypeError):
        pass
    return offset, scale


def uv_component_type(gltf: dict) -> int:
    """componentType de TEXCOORD_0 (5126=float, 5123=ushort, 5121=ubyte)."""
    try:
        idx = gltf["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"]
        return gltf["accessors"][idx].get("componentType", 5126)
    except (KeyError, IndexError):
        return 5126


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------
def convert(src: Path, outdir: Path, target_height=150.0, scale=None,
            weld=True, inplace=False, backup=True, formats=("glb", "3mf", "stl"),
            autoscale=True):

    gltf = read_glb_json(src)
    req = gltf.get("extensionsRequired", [])
    used = gltf.get("extensionsUsed", [])
    print(f"  generator          : {gltf.get('asset', {}).get('generator', '?')}")
    print(f"  extensionsRequired : {req or 'aucune'}")
    print(f"  extensionsUsed     : {used or 'aucune'}")

    if "KHR_draco_mesh_compression" in req:
        raise RuntimeError(
            "GLB compresse en Draco : decompresse d'abord avec\n"
            "    npx @gltf-transform/cli decompress in.glb out.glb"
        )

    scene = trimesh.load(src, process=False)
    mesh = scene.to_mesh() if isinstance(scene, trimesh.Scene) else scene
    if mesh is None or len(mesh.faces) == 0:
        raise RuntimeError("aucune geometrie exploitable dans le fichier")
    print(f"  mesh brut          : {len(mesh.vertices)} verts / {len(mesh.faces)} faces")

    # --- UV : denormalisation + bake du texture transform -------------------
    if getattr(mesh.visual, "uv", None) is not None and len(mesh.visual.uv):
        uv = np.asarray(mesh.visual.uv, dtype=np.float64)
        divisor = {5123: 65535.0, 5121: 255.0}.get(uv_component_type(gltf))
        if divisor and uv.max() > 1.5:  # flag "normalized" ignore par le loader
            uv = uv / divisor
            print(f"  UV                 : renormalisees (/{divisor:.0f})")
        off, sca = texture_transform(gltf)
        if not (np.allclose(off, 0) and np.allclose(sca, 1)):
            uv = uv * sca + off
            print(f"  texture_transform  : bake (scale={sca}, offset={off})")
        mesh.visual.uv = uv

    # --- Topologie ----------------------------------------------------------
    if weld:
        before = len(mesh.vertices)
        mesh.merge_vertices(merge_tex=True, merge_norm=True)
        if before != len(mesh.vertices):
            print(f"  weld               : {before} -> {len(mesh.vertices)} verts")

    keep = mesh.nondegenerate_faces()
    if not keep.all():
        print(f"  faces degenerees   : {int((~keep).sum())} supprimees")
        mesh.update_faces(keep)
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    print(f"  watertight         : {mesh.is_watertight} | bodies : {mesh.body_count}")
    if not mesh.is_watertight:
        print("  [!] mesh non etanche : le slicer peut generer des artefacts")

    # --- Echelle ------------------------------------------------------------
    ext = mesh.extents.copy()
    print(f"  bbox natif         : {ext[0]:.3f} x {ext[1]:.3f} x {ext[2]:.3f} (Y-up)")
    if scale is None:
        biggest = float(ext.max())
        if autoscale and AUTOSCALE_MIN <= biggest <= AUTOSCALE_MAX:
            scale = 1.0
            print("  echelle            : deja plausible en mm, inchangee")
        else:
            scale = float(target_height) / float(ext[1])
    if not np.isclose(scale, 1.0):
        mesh.apply_scale(scale)
        print(f"  facteur d'echelle  : x{scale:.4f}")

    # --- Sorties ------------------------------------------------------------
    written = []

    if inplace:
        if backup:
            bak = src.with_suffix(src.suffix + ".bak")
            if not bak.exists():
                shutil.copy2(src, bak)
                print(f"  backup             : {bak.name}")
        tmp = src.with_suffix(".tmp.glb")
        trimesh.Scene(mesh).export(tmp)
        tmp.replace(src)          # atomique sur le meme volume
        written.append(src)
        print(f"  -> {src.name} (remplace)")
    else:
        outdir.mkdir(parents=True, exist_ok=True)
        stem = src.stem[:48].rstrip("_")
        if "glb" in formats:
            p = outdir / f"{stem}_fixed.glb"
            trimesh.Scene(mesh).export(p)
            written.append(p)
            print(f"  -> {p.name}")

        # Z-up + pose sur plateau pour les formats slicer
        for fmt in [f for f in formats if f in ("3mf", "stl", "obj", "ply")]:
            zup = mesh.copy()
            zup.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
            zup.apply_translation([0, 0, -zup.bounds[0][2]])
            p = outdir / f"{stem}.{fmt}"
            zup.export(p)
            written.append(p)
            print(f"  -> {p.name}")

    d = mesh.extents
    print(f"  taille finale      : {d[0]:.1f} x {d[2]:.1f} x {d[1]:.1f} mm (L x P x H)")
    return written


def main():
    ap = argparse.ArgumentParser(description=f"GLB -> Bambu Studio (v{VERSION})")
    ap.add_argument("input", type=Path, nargs="+")
    ap.add_argument("-o", "--outdir", type=Path, default=Path("out"))
    ap.add_argument("--inplace", action="store_true",
                    help="ecrase le .glb source au lieu d'ecrire dans outdir")
    ap.add_argument("--no-backup", action="store_true",
                    help="avec --inplace, ne cree pas de .glb.bak")
    ap.add_argument("--height", type=float, default=150.0,
                    help="hauteur cible en mm si rescale necessaire (defaut 150)")
    ap.add_argument("--scale", type=float, default=None,
                    help="facteur d'echelle brut, prioritaire sur --height")
    ap.add_argument("--no-autoscale", action="store_true",
                    help="force le rescale meme si la taille semble deja correcte")
    ap.add_argument("--formats", default="glb,3mf,stl",
                    help="sorties separees par des virgules (glb,3mf,stl,obj,ply)")
    ap.add_argument("--no-weld", action="store_true")
    a = ap.parse_args()

    formats = tuple(f.strip().lower() for f in a.formats.split(",") if f.strip())
    failed = 0

    for src in a.input:
        print(f"\n[{src.name}]")
        if not src.exists():
            print("  [!] introuvable")
            failed += 1
            continue
        try:
            convert(src, a.outdir, a.height, a.scale,
                    weld=not a.no_weld, inplace=a.inplace, backup=not a.no_backup,
                    formats=formats, autoscale=not a.no_autoscale)
        except Exception as e:
            print(f"  [!] ECHEC : {type(e).__name__}: {e}")
            failed += 1

    if failed:
        print(f"\n{failed} fichier(s) en echec.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
