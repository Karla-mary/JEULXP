import sys; sys.path.insert(0,'/home/claude/v2/perso')
from perso import *; from fiches import P as FI
import subprocess
def rendu(nom,ob):
    S=bpy.context.scene; w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.6,.66,1)
    for r,e in(((.9,0,.6),2.4),((1.1,0,-1.2),.8)): l=bpy.data.lights.new('l','SUN');l.energy=e;l.angle=.2;o=bpy.data.objects.new('l',l);o.rotation_euler=r;S.collection.objects.link(o)
    S.render.engine='CYCLES';S.cycles.samples=14;S.cycles.use_denoising=True; h=max(v.co.z for v in ob.data.vertices)
    for k,(p,f,W,H) in{'corps':((1.1,-3.3,1.2),50,300,560),'visage':((.22,-.95,h-.13),60,420,560)}.items():
        c=bpy.data.cameras.new('c');c.lens=f;o=bpy.data.objects.new('c',c);o.location=p;S.collection.objects.link(o);S.camera=o; from mathutils import Vector; t=Vector((0,-.05,h*.5 if k=='corps' else h-.15)); o.rotation_euler=(t-Vector(p)).to_track_quat('-Z','Y').to_euler()
        S.render.resolution_x=W;S.render.resolution_y=H;S.render.filepath=f'/tmp/r_{nom}_{k}.png';bpy.ops.render.render(write_still=True)
for nom in sys.argv[2:]:
    ob,ao=exporter(nom,FI[nom]); print(nom,len(ob.data.vertices),flush=True)
    if 'r' in sys.argv[1]: rendu(nom,ob)
    if 'e' in sys.argv[1]:
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); ao.select_set(True)
        bpy.ops.export_scene.gltf(filepath=f'/home/claude/v2/perso/glb/{nom}.glb',use_selection=True,export_format='GLB',export_image_format='JPEG',export_jpeg_quality=86,export_morph_normal=False,export_animations=False,export_skins=True,export_yup=True,export_tangents=False,export_try_sparse_sk=True)
