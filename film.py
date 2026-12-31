import bpy, math, sys, argparse
from mathutils import Vector

def args():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--title",default="Cerita Pertama"); p.add_argument("--seconds",type=int,default=12)
    p.add_argument("--fps",type=int,default=24); p.add_argument("--width",type=int,default=720)
    p.add_argument("--height",type=int,default=1280); p.add_argument("--output",required=True)
    return p.parse_args(argv)

def mat(name,color,rough=0.8):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.roughness=rough; return m

def cube(name,loc,scale,material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("soft low-poly edges","BEVEL"); mod.width=bevel; mod.segments=1
        o.modifiers.new("weighted normals","WEIGHTED_NORMAL")
    return o

def ico(name,loc,scale,material,sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material); return o

def character(prefix,x,shirt,skin,pants,hair):
    parts={}
    parts["body"]=cube(prefix+"_body",(x,0,1.55),(.78,.42,.9),shirt,.07)
    parts["head"]=ico(prefix+"_head",(x,0,2.35),(.34,.32,.38),skin,2)
    parts["hair"]=ico(prefix+"_hair",(x,-.015,2.61),(.36,.34,.19),hair,1)
    parts["legL"]=cube(prefix+"_legL",(x-.2,0,.68),(.22,.27,.72),pants,.035)
    parts["legR"]=cube(prefix+"_legR",(x+.2,0,.68),(.22,.27,.72),pants,.035)
    parts["armL"]=cube(prefix+"_armL",(x-.53,0,1.58),(.2,.24,.72),skin,.04)
    parts["armR"]=cube(prefix+"_armR",(x+.53,0,1.58),(.2,.24,.72),skin,.04)
    # Simple eyes on front (-Y)
    for dx in [-.12,.12]:
        ico(prefix+"_eye",(x+dx,-.295,2.39),(.045,.025,.055),mat("Eye black",(0.025,.02,.02)),2)
    return parts

def key(o,frame,loc=None,rot=None):
    if loc is not None: o.location=loc; o.keyframe_insert(data_path="location",frame=frame)
    if rot is not None: o.rotation_euler=rot; o.keyframe_insert(data_path="rotation_euler",frame=frame)

def main():
    a=args(); bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    sc=bpy.context.scene; engines={e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items}
    sc.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x=a.width; sc.render.resolution_y=a.height; sc.render.resolution_percentage=100
    sc.render.fps=a.fps; sc.frame_end=a.seconds*a.fps
    sc.world.color=(.12,.12,.12)
    ground=mat("Warm ground",(.19,.28,.22)); shirt1=mat("Coral shirt",(.8,.16,.12)); shirt2=mat("Mustard shirt",(.9,.55,.08))
    skin=mat("Warm skin",(.72,.43,.28)); pants=mat("Dark trousers",(.07,.12,.2)); hair=mat("Dark hair",(.035,.025,.02))
    leaf=mat("Leaf green",(.12,.42,.19)); trunk=mat("Tree trunk",(.25,.13,.06))
    cube("Ground",(0,0,-.15),(12,12,.3),ground)
    # Stylized palms as environmental props
    for x in [-3.2,3.2]:
        cube("Palm trunk",(x,.8,1.5),(.22,.22,3),trunk)
        for ang in range(0,360,60):
            rad=math.radians(ang)
            leafobj=ico("Palm leaf",(x+math.cos(rad)*.8,.8+math.sin(rad)*.8,2.85),(.95,.18,.12),leaf,1)
            leafobj.rotation_euler[1]=-.25
    c1=character("Raka",-1.0,shirt1,skin,pants,hair)
    c2=character("Dimas",1.0,shirt2,skin,pants,hair)
    # Character acting: approach, stop, turn toward each other, raise arms, react
    for c,sign in [(c1,1),(c2,-1)]:
        for part in ["body","head","legL","legR","armL","armR"]:
            o=c[part]; base=o.location.copy()
            if part=="legL":
                for f,ang in [(1,0),(a.fps,0.45),(2*a.fps,0),(3*a.fps,-.35),(4*a.fps,0)]:
                    key(o,f,rot=(ang,0,0))
            elif part=="legR":
                for f,ang in [(1,0),(a.fps,-.4),(2*a.fps,0),(3*a.fps,.35),(4*a.fps,0)]:
                    key(o,f,rot=(ang,0,0))
            elif part=="armR":
                for f,ang in [(1,0),(2*a.fps,0),(2*a.fps+8, -1.0),(3*a.fps, -.8),(4*a.fps,0)]:
                    key(o,f,rot=(ang,0,0))
            elif part=="head":
                for f,ang in [(1,0),(2*a.fps,0),(2*a.fps+10,.12*sign),(3*a.fps,0)]:
                    key(o,f,rot=(0,0,ang))
            else:
                key(o,1,loc=base); key(o,2*a.fps,loc=(base.x-sign*.45,base.y,base.z))
                key(o,4*a.fps,loc=(base.x-sign*.45,base.y,base.z))
    # Camera, lights
    bpy.ops.object.camera_add(location=(0,-10,3.1)); cam=bpy.context.object
    cam.rotation_euler=(Vector((0,0,1.35))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type="ORTHO"; cam.data.ortho_scale=7.6; sc.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(0,-4,7)); bpy.context.object.data.energy=850; bpy.context.object.data.shape="DISK"; bpy.context.object.data.size=6
    bpy.ops.object.light_add(type="AREA",location=(4,3,5)); bpy.context.object.data.energy=500
    sc.view_settings.view_transform="Standard"
    sc.render.image_settings.file_format="FFMPEG"; sc.render.ffmpeg.format="MPEG4"; sc.render.ffmpeg.codec="H264"
    sc.render.filepath=a.output
    # Smooth interpolation for readable motion
    for ob in bpy.data.objects:
        if ob.animation_data and ob.animation_data.action:
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation="BEZIER"
    sc.frame_set(1)
    bpy.ops.render.render(animation=True)

if __name__=="__main__": main()
