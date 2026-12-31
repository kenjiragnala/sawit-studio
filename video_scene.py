import bpy, sys, argparse
from mathutils import Vector
def parse():
    av=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--video",required=True); p.add_argument("--title",default="Video"); p.add_argument("--output",required=True)
    return p.parse_args(av)
def main():
    a=parse(); bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    # Editable 3D stage: source video is mapped onto a plane as a reference plate.
    img=bpy.data.images.load(a.video, check_existing=False); img.source="MOVIE"
    mat=bpy.data.materials.new("Video plate material"); mat.use_nodes=True
    nodes=mat.node_tree.nodes; nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial"); em=nodes.new("ShaderNodeEmission")
    tex=nodes.new("ShaderNodeTexImage"); tex.image=img
    tex.image_user.frame_duration=250; tex.image_user.use_auto_refresh=True
    mat.node_tree.links.new(tex.outputs["Color"],em.inputs["Color"]); mat.node_tree.links.new(em.outputs[0],out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0,0,1.5))
    plane=bpy.context.object; plane.name="VIDEO_REFERENCE_PLATE"; plane.scale=(4,2.25,1); plane.data.materials.append(mat)
    bpy.ops.object.camera_add(location=(0,-10,1.5)); cam=bpy.context.object
    cam.rotation_euler=(Vector((0,0,1.5))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"; cam.data.ortho_scale=9; scene.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(0,-3,6)); bpy.context.object.data.energy=600
    bpy.ops.object.light_add(type="AREA",location=(4,2,4)); bpy.context.object.data.energy=350
    # Add editable floor and labeled scene collection.
    floor_mat=bpy.data.materials.new("Stage floor"); floor_mat.diffuse_color=(.08,.12,.09,1)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-1))
    bpy.context.object.name="EDITABLE_STAGE_FLOOR"; bpy.context.object.data.materials.append(floor_mat)
    engines={e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items}
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"; scene.render.resolution_x=1280; scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.frame_start=1; scene.frame_end=250
    scene.render.image_settings.file_format="PNG"
    scene.world.color=(.12,.12,.12)
    bpy.ops.wm.save_as_mainfile(filepath=a.output)
if __name__=="__main__": main()
