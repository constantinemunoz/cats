import bpy
s = bpy.context.scene
lamp = bpy.data.objects["High Bay.027"].material_slots[1].material.node_tree.nodes["Emission"].inputs["Strength"]
glow = bpy.data.materials["Ice.001"].node_tree.nodes["Logo Glow"].outputs[0]
out = []
for f in range(-6, 65):
    s.frame_set(2000 + f)
    out.append("%d:%.1f%%/%.2f" % (f, lamp.default_value / 168.0 * 100, glow.default_value))
print("VC cg2 house-light % / logo emission strength per local frame:")
print("VC " + "  ".join(out))
out = []
for f in range(-6, 66):
    s.frame_set(1000 + f)
    on = [o for o in bpy.data.objects if o.name.startswith("High Bay") and o.material_slots[1].material.node_tree.nodes["Emission"].inputs["Strength"].default_value > 0]
    tot = sum(o.material_slots[1].material.node_tree.nodes["Emission"].inputs["Strength"].default_value for o in on) / 168.0 / 60 * 100
    out.append("%d:%d/%.0f%%" % (f, len(on), tot))
print("VC cg1 lamps lit (of 60) / total output % per local frame:")
print("VC " + "  ".join(out))
out = []
for f in range(24, 38):
    s.frame_set(3000 + f); out.append("%d:%.1f%%" % (f, lamp.default_value / 168.0 * 100))
print("VC cg3 house-light %: " + "  ".join(out))
