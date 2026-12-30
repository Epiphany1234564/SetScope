"""Read the editor world. No asset edits, level loads or saves in this module."""
from collections import Counter

import unreal as ue

from .schema import registered_size


def path(obj):
    return obj.get_path_name()


def enum_name(value):
    return value.name.lower().removeprefix("blend_")


def editor_actors():
    return ue.get_editor_subsystem(ue.EditorActorSubsystem)


def world_name():
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not world:
        raise RuntimeError("Open a level before running SetScope")
    return path(world).split(".")[0]


class Collector:
    def __init__(self):
        self.meshes = {}
        self.materials = {}
        self.textures = {}
        self.errors = Counter()
        self.examples = {}

    def read(self, field, obj, fn, fallback=None):
        try:
            return fn()
        except Exception as exc:
            # Unreal reflection can throw a plain Exception. Keep coverage explicit.
            self.errors[field] += 1
            self.examples.setdefault(field, f"{path(obj)} ({type(exc).__name__})")
            return fallback

    def texture(self, tex):
        key = path(tex)
        if key not in self.textures:
            def dimension(axis):
                n = getattr(tex, "blueprint_get_size_" + axis)()
                if n <= 0:
                    raise ValueError("unavailable dimensions")
                return n
            # In a freshly loaded rendered world, UE may return a temporary
            # 32x32 texture until compilation finishes. Read persisted asset data first.
            size = None
            package, _, name = key.partition(".")
            if name and not package.startswith("/Engine/Transient"):
                registry = ue.AssetRegistryHelpers.get_asset_registry()
                entries = self.read("texture registry", tex,
                                    lambda: registry.get_assets_by_package_name(package))
                for item in entries or ():
                    if str(item.asset_name) == name:
                        size = registered_size(self.read("texture metadata", tex,
                                                         lambda: item.get_tag_value("Dimensions")))
                        break
            self.textures[key] = {
                "width": size[0] if size else self.read("width", tex, lambda: dimension("x")),
                "height": size[1] if size else self.read("height", tex, lambda: dimension("y")),
                "size_source": "registry" if size else "editor",
                "never_stream": self.read("never_stream", tex, lambda: tex.get_editor_property("never_stream")),
            }
        return key

    def linked_textures(self, mat, base):
        # get_used_textures accepts a Material, not a MaterialInstance. Keep the
        # parent candidates, then union effective global 2D parameters by path.
        lib = ue.MaterialEditingLibrary
        textures = list(self.read("base textures", mat, lambda: lib.get_used_textures(base), []))
        for name in self.read("texture names", mat, lambda: lib.get_texture_parameter_names(base), []):
            if isinstance(mat, ue.MaterialInstance):
                value = self.read("instance parameter", mat,
                                  lambda: lib.get_material_instance_texture_parameter_value(mat, name))
            else:
                value = self.read("base parameter", mat,
                                  lambda: lib.get_material_default_texture_parameter_value(base, name))
            textures.append(value)
        if isinstance(mat, ue.MaterialInstanceConstant):
            params = self.read("texture overrides", mat, lambda: mat.get_editor_property("texture_parameter_values"), [])
            for param in params:
                textures.append(self.read("texture override", mat, lambda: param.get_editor_property("parameter_value")))
        return sorted({self.texture(t) for t in textures if isinstance(t, ue.Texture2D)})

    def material(self, mat):
        if mat is None:
            return None
        key = path(mat)
        if key not in self.materials:
            base = self.read("material parent", mat, mat.get_base_material)
            self.materials[key] = {
                "blend": self.read("base blend", mat, lambda: enum_name(base.get_editor_property("blend_mode"))),
                "textures": self.linked_textures(mat, base) if base else [],
            }
        return key

    def component(self, comp):
        mesh = comp.get_editor_property("static_mesh")
        if not mesh:
            return None
        count = comp.get_instance_count() if isinstance(comp, ue.InstancedStaticMeshComponent) else 1
        if not count:
            return None
        key = path(mesh)
        if key not in self.meshes:
            lods = self.read("LODs", mesh, mesh.get_num_lods)
            self.meshes[key] = {
                "triangles": self.read("LOD0", mesh, lambda: mesh.get_num_triangles(0)) if lods else None,
                "lods": lods,
                "nanite": self.read("Nanite", mesh,
                                    lambda: mesh.get_editor_property("nanite_settings").get_editor_property("enabled")),
            }
        return {"asset": key, "count": count, "name": comp.get_name(),
                "materials": [self.material(m) for m in comp.get_materials()]}

    def light(self, comp):
        prop = comp.get_editor_property
        local = isinstance(comp, ue.LocalLightComponent)
        return {
            "name": comp.get_name(), "kind": comp.get_class().get_name(),
            "mobility": enum_name(prop("mobility")), "shadows": prop("cast_shadows"),
            "active": bool(prop("affects_world") and prop("visible") and prop("intensity") > 0),
            "radius": round(prop("attenuation_radius")) if local else None,
        }

    def actor(self, obj):
        meshes, lights = [], []
        for kind, target, read in [(ue.StaticMeshComponent, meshes, self.component),
                                   (ue.LightComponent, lights, self.light)]:
            for comp in obj.get_components_by_class(kind):
                # Editor camera proxies are real mesh components in an interactive world.
                # They disappear in commandlets and must not count as level geometry.
                if comp.get_editor_property("is_editor_only"):
                    continue
                row = self.read(kind.__name__, comp, lambda: read(comp))
                if row:
                    target.append(row)
        loc = obj.get_actor_location()
        return {"path": path(obj), "label": obj.get_actor_label() or obj.get_name(),
                "folder": str(obj.get_folder_path()) if str(obj.get_folder_path()) != "None" else "",
                "xyz": [round(n, 1) for n in (loc.x, loc.y, loc.z)],
                "meshes": sorted(meshes, key=lambda r: r["name"]),
                "lights": sorted(lights, key=lambda r: r["name"])}

    def capture(self, selected=False, progress=None):
        system = editor_actors()
        actors = system.get_selected_level_actors() if selected else system.get_all_level_actors()
        if selected and not actors:
            raise ValueError("Select actors first")
        rows = []
        for index, actor in enumerate(actors):
            if progress and index % 32 == 0:
                progress(index, len(actors))
            row = self.read("actor", actor, lambda: self.actor(actor))
            if row and (selected or row["meshes"] or row["lights"]):
                rows.append(row)
        mode = "commandlet" if "-run=pythonscript" in ue.SystemLibrary.get_command_line().lower() else "editor"
        return {"schema": 1, "mode": mode, "scene": world_name(), "engine": ue.SystemLibrary.get_engine_version().split("-")[0],
                "scope": "selected" if selected else "loaded", "actors": sorted(rows, key=lambda r: r["path"]),
                "meshes": self.meshes, "materials": self.materials, "textures": self.textures,
                "warnings": [f"{key} × {count} · {self.examples[key]}" for key, count in sorted(self.errors.items())]}


def capture(selected=False, progress=None):
    return Collector().capture(selected, progress)
