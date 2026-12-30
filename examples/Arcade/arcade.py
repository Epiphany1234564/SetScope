"""Create an ephemeral modular arcade. Run ONLY in the included blank sample."""
import sys
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from setscope.capture import capture, editor_actors, world_name


def build():
    if ue.SystemLibrary.get_game_name() != "Arcade" or not world_name().startswith(("/Temp/Untitled", "/Engine/Maps/Entry")):
        raise RuntimeError("Use the empty Arcade sample project only")
    system = editor_actors()
    if any(a.get_actor_label().startswith("SS_") for a in system.get_all_level_actors()):
        raise RuntimeError("Reopen a fresh blank level before rebuilding")
    lib = ue.MaterialEditingLibrary
    material = ue.new_object(ue.Material, name="M_Arcade")
    expr = lib.create_material_expression(material, ue.MaterialExpressionTextureSampleParameter2D)
    expr.set_editor_property("parameter_name", "Surface")
    expr.set_editor_property("texture", ue.load_asset("/Engine/EngineMaterials/DefaultDiffuse"))
    lib.connect_material_property(expr, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    tile = ue.new_object(ue.MaterialInstanceConstant, name="MI_Tile")
    lib.set_material_instance_parent(tile, material)
    lib.set_material_instance_texture_parameter_value(tile, "Surface", ue.load_asset("/Engine/EngineMaterials/DefaultDiffuse"))
    shapes = {n: ue.load_asset("/Engine/BasicShapes/" + n) for n in ("Cube", "Sphere", "Cylinder")}

    def piece(label, shape, xyz, scale):
        actor = system.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(*xyz))
        actor.set_actor_label("SS_" + label)
        comp = actor.get_component_by_class(ue.StaticMeshComponent)
        comp.set_static_mesh(shapes[shape])
        comp.set_material(0, tile)
        actor.set_actor_scale3d(ue.Vector(*scale))
        return comp

    piece("Walkway", "Cube", (0, 0, -10), (20, 6, .2))
    for y in (-220, 220):
        piece(f"Canopy_{y}", "Cube", (0, y, 360), (20, .65, .3))
        for i, x in enumerate(range(-900, 901, 300)):
            piece(f"Column_{y}_{i}", "Cylinder", (x, y, 175), (.4, .4, 3.5))
    lanterns, lights = [], []
    for i, x in enumerate(range(-750, 751, 300)):
        for y in (-150, 150):
            lanterns.append(piece(f"Lantern_{y}_{i}", "Sphere", (x, y, 285), (.52, .52, .68)))
        actor = system.spawn_actor_from_class(ue.PointLight, ue.Vector(x, 0, 225))
        actor.set_actor_label(f"SS_Key_{i}")
        light = actor.get_component_by_class(ue.PointLightComponent)
        light.set_mobility(ue.ComponentMobility.MOVABLE)
        light.set_cast_shadows(True)
        light.set_attenuation_radius(1200)
        lights.append(light)

    # A camera creates an editor-only visualization mesh in the full editor.
    # It must leave the geometry inventory unchanged.
    camera = system.spawn_actor_from_class(ue.CameraActor, ue.Vector(-1100, 0, 160))
    camera.set_actor_label("SS_Camera")
    before = capture()
    assert all(a["label"] != "SS_Camera" for a in before["actors"])
    # Illustrate a tradeoff, not an automatic optimization.
    for i, light in enumerate(lights):
        light.set_cast_shadows(i % 2 == 0)
        light.set_attenuation_radius(650)
    for comp in lanterns[1::2]:
        comp.set_static_mesh(shapes["Cylinder"])
        comp.set_material(0, tile)
    after = capture()
    for snap in (before, after):
        snap["display"] = "Lantern Arcade"
    return before, after


if __name__ == "__main__":
    import json
    out = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "SetScope"
    out.mkdir(parents=True, exist_ok=True)
    before, after = build()
    for name, snap in [("before", before), ("after", after)]:
        (out / (name + ".json")).write_text(json.dumps(snap, indent=2), encoding="utf-8")
    from setscope.audit import audit
    from setscope.output import read_json, save
    from setscope import editor

    limits = read_json(ROOT / "profiles/arcade.json")
    report = audit(after, limits, before)
    page = save(report, out)
    assert not report["warnings"] and not report["comparison_warnings"]
    assert report["totals"]["movable_shadows"] == 3
    assert report["previous"]["movable_shadows"] == 6
    assert report["totals"]["placements"] == 29
    assert report["totals"]["placed_triangles"] < report["previous"]["placed_triangles"]
    assert any(f["rule"] == "T01" and len(f["actors"]) == 29 for f in report["findings"])
    assert any(f["status"] == "worse" for f in report["findings"])
    # Test picking and re-reading selection against the running editor.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as scratch:
        live = editor.scan(out=Path(scratch) / "live", profile=ROOT / "profiles/arcade.json",
                           baseline=out / "before.json", open_browser=False)
        session = read_json(live.with_name("report.json")).get("session")
        selected = "N/A (commandlet)"
        if session:
            selected = editor.pick(1, session)
            assert selected == len(report["findings"][0]["actors"])
            assert len(capture(selected=True)["actors"]) == selected
            editor_actors().clear_actor_selection_set()
    ue.log(f"SETSCOPE_ARCADE_OK | {page} | selected {selected}")
