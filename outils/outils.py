# ---------------------------------------------------------------- formes
def box(x, y, z, sx, sy, sz, m, rz=0, bev=.008, rx=0, ry=0):
    """Boîte posée : (x,y) centre, z = bas."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z+sz/2), rotation=(rx, ry, rz))
    o = bpy.context.object; o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev and min(sx, sy, sz) > bev*2.5:
        b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 1
    o.data.materials.append(m); collision(x, y, z, sx, sy, sz, rz, rx or ry); return o
def cyl(x, y, z, r, h, m, r2=None, rx=0, ry=0, v=28):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(x, y, z+h/2), rotation=(rx, ry, 0))
    o = bpy.context.object; o.data.materials.append(m)
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else None
    if r > .08 and not rx: collision(x, y, z, r*1.7, r*1.7, h, 0, 0)
    return o
def sph(x, y, z, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z)); o = bpy.context.object
    bpy.ops.object.shade_smooth(); o.data.materials.append(m); return o
def barre(a, b, r, m):
    a, b = Vector(a), Vector(b); d = b-a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a+b)/2, vertices=10)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m); return o
def texte(t, x, y, z, taille, m, rot=(math.pi/2, 0, 0)):
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = taille; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = .0008
    o = bpy.data.objects.new("t", c); o.location = (x, y, z); o.rotation_euler = rot; c.materials.append(m); COL.objects.link(o); return o
def aire(x, y, z, sx, sy, e, c, rot=(0, 0, 0), visible=False):
    d = bpy.data.lights.new("a", "AREA"); d.shape = "RECTANGLE"; d.size = sx; d.size_y = sy; d.energy = e; d.color = c
    o = bpy.data.objects.new("a", d); o.location = (x, y, z); o.rotation_euler = rot; COL.objects.link(o)
    o.visible_camera = visible; return o
def spot(x, y, z, cible, e, c, ang=60, r=.08):
    d = bpy.data.lights.new("s", "SPOT"); d.energy = e; d.color = c; d.spot_size = math.radians(ang); d.spot_blend = .6; d.shadow_soft_size = r
    o = bpy.data.objects.new("s", d); o.location = (x, y, z); o.rotation_euler = (Vector(cible)-o.location).to_track_quat("-Z", "Y").to_euler(); COL.objects.link(o)
def point(x, y, z, e, c, r=.06):
    d = bpy.data.lights.new("p", "POINT"); d.energy = e; d.color = c; d.shadow_soft_size = r
    o = bpy.data.objects.new("p", d); o.location = (x, y, z); COL.objects.link(o)
def soleil(rot, e, c, ang=.04):
    d = bpy.data.lights.new("so", "SUN"); d.energy = e; d.color = c; d.angle = ang
    o = bpy.data.objects.new("so", d); o.rotation_euler = rot; COL.objects.link(o)
def monde(c, f):
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = f
def camera(pos, cible, focale=28):
    d = bpy.data.cameras.new("c"); d.lens = focale; o = bpy.data.objects.new("c", d); o.location = pos
    o.rotation_euler = (Vector(cible)-Vector(pos)).to_track_quat("-Z", "Y").to_euler(); COL.objects.link(o); S.camera = o

# ---------------------------------------------------------------- accessoires
def ruban(a, b, z1, z2, fleche=.12, t="POLICE LINE   DO NOT CROSS   "):
    """Ruban jaune légèrement détendu entre deux points."""
    N = 40; v = []; f = []; a, b = Vector(a), Vector(b)
    for i in range(N+1):
        u = i/N; p = a.lerp(b, u); z = z1+(z2-z1)*u - fleche*4*u*(1-u); tw = .012*math.sin(u*17)
        v += [(p.x, p.y+tw, z), (p.x, p.y-tw, z+.085)]
    f = [(2*i, 2*i+2, 2*i+3, 2*i+1) for i in range(N)]
    me = bpy.data.meshes.new("r"); me.from_pydata(v, [], f); o = bpy.data.objects.new("r", me); COL.objects.link(o)
    me.materials.append(jaune())
    d = b-a; ang = math.atan2(d.y, d.x); L = d.length; nb = max(1, int(L/1.15))
    for k in range(nb):
        u = (k+.5)/nb; p = a.lerp(b, u); z = z1+(z2-z1)*u - fleche*4*u*(1-u)+.042
        pente = ((z2-z1) - fleche*4*(1-2*u))/L
        nrm = Vector((math.sin(ang), -math.cos(ang), 0))*.016
        texte("POLICE  LINE", p.x+nrm.x, p.y+nrm.y, z, .062, noir(), (math.pi/2, -math.atan(pente), ang))
def marqueur(n, x, y, rz=0, z=0):
    o = box(x, y, z, .15, .10, .19, jaune(), rz, .006)
    for v in o.data.vertices:
        if v.co.z > 0: v.co.y *= .15
    inc = math.atan2(.0425, .19)
    c, s = math.cos(rz), math.sin(rz); dy = -.0315
    texte(str(n), x - s*dy, y + c*dy, z+.095, .13, noir(), (math.pi/2-inc, 0, rz))
def chaise(x, y, rz=0, m=None, couche=False):
    m = m or noir(); P = []
    P.append(box(0, 0, .44, .42, .42, .05, m)); P.append(box(0, .2, .5, .40, .035, .42, m))
    for a in (-.18, .18):
        for b in (-.18, .18): P.append(box(a, b, 0, .03, .03, .45, metal(), bev=0))
    e = bpy.data.objects.new("e", None); COL.objects.link(e)
    for p in P: p.parent = e
    e.location = (x, y, 0); e.rotation_euler = (0, 0, rz)
    if couche: e.rotation_euler = (math.pi/2, 0, rz); e.location.z = .22
    return e
def store(x, y0, y1, z0, z1, axe="x"):
    """Store vénitien ; plan perpendiculaire à l'axe donné."""
    n = int((z1-z0)/.065)
    for i in range(n):
        z = z0+i*.065
        if axe == "x": box(x, (y0+y1)/2, z, .05, y1-y0, .004, blanc(), bev=0, ry=.55)
        else: box((y0+y1)/2, x, z, y1-y0, .05, .004, blanc(), bev=0, rx=-.55)
def mur_fen(axe, pos, a0, a1, h, fens, m, ep=.2):
    """Mur troué de fenêtres (c0,c1,z0,z1)."""
    def b(c0, c1, z0, z1, mm=m, e=ep, d=0):
        if c1-c0 < .001 or z1-z0 < .001: return
        if axe == "x": box(pos+d, (c0+c1)/2, z0, e, c1-c0, z1-z0, mm, bev=0)
        else: box((c0+c1)/2, pos+d, z0, c1-c0, e, z1-z0, mm, bev=0)
    c = a0
    for (f0, f1, z0, z1) in fens:
        b(c, f0, 0, h); b(f0, f1, 0, z0); b(f0, f1, z1, h)
        for q in (f0, f1): b(q-.04, q+.04, z0-.04, z1+.04, bois(), ep+.06)
        b(f0-.08, f1+.08, z0-.06, z0, bois(), ep+.12); b(f0-.04, f1+.04, z1, z1+.07, bois(), ep+.06)
        b((f0+f1)/2-.02, (f0+f1)/2+.02, z0, z1, bois(), .05); b(f0, f1, (z0+z1)/2-.02, (z0+z1)/2+.02, bois(), .05)
        c = f1
    b(c, a1, 0, h)
def dossiers(x, y, z, n):
    for i in range(n):
        box(x+R.uniform(-.02, .02), y+R.uniform(-.02, .02), z, .24, .32, .018, R.choice([kraft(), kraft(), papier()]), R.uniform(-.2, .2), 0); z += .0185
def lampe_bureau(x, y, z, e=12):
    vert = mat("vert", (.03, .13, .08), .3)
    cyl(x, y, z, .08, .02, metal()); cyl(x, y, z+.02, .01, .3, metal()); box(x, y, z+.32, .28, .12, .06, vert, bev=.02)
    aire(x, y, z+.315, .22, .08, e, (1, .78, .5))
def bibli(x, y, rz, L=1.6, H=2.3):
    P = [box(0, .14, 0, L, .02, H, bois()), box(-L/2, 0, 0, .04, .3, H, bois()), box(L/2, 0, 0, .04, .3, H, bois())]
    teintes = [(.16, .05, .04), (.05, .08, .13), (.10, .11, .07), (.30, .25, .17), (.08, .07, .07), (.22, .13, .07), (.16, .18, .20)]
    for k in range(7):
        z = .06+k*(H-.08)/6; P.append(box(0, 0, z-.03, L, .3, .03, bois(), bev=0))
        if k == 6: break
        c = -L/2+.04
        while c < L/2-.08:
            w = R.uniform(.02, .05); h = R.uniform(.2, .31)
            if R.random() < .93: i = R.randrange(7); P.append(box(c+w/2, -.02, z, w*.94, .2, h, mat(f"livre{i}", teintes[i], .7), bev=0))
            c += w
    e = bpy.data.objects.new("e", None); COL.objects.link(e)
    for p in P: p.parent = e
    e.location = (x, y, 0); e.rotation_euler = (0, 0, rz)
def cadre(x, y, z, w, h, c, axe="y"):
    i = mat(f"toile{c}", c, .7, var=.4, scale=14)
    if axe == "y": box(x, y, z, w, .04, h, bois()); box(x, y-.015, z+.05, w-.1, .03, h-.1, i, bev=0)
    else: box(x, y, z, .04, w, h, bois()); box(x+.015, y, z+.05, .03, w-.1, h-.1, i, bev=0)
def moniteur(x, y, z, rz=0):
    """Vieil écran cathodique."""
    pl = mat("plast", (.46, .43, .35), .6); c, s = math.cos(rz), math.sin(rz)
    g = lambda dx, dy: (x+c*dx-s*dy, y+s*dx+c*dy)
    box(*g(0, 0), z, .2, .2, .04, pl, rz); box(*g(0, 0), z+.04, .40, .10, .34, pl, rz, .015); box(*g(0, .17), z+.07, .30, .28, .27, pl, rz, .03)
    box(*g(0, -.048), z+.085, .32, .01, .25, mat("ecran", (.10, .20, .26), .2, emit=.7), rz, 0)
    box(*g(0, -.32), z, .42, .15, .02, pl, rz)
def bureau(x, y, rz=0, crt=True, lampe=True):
    c, s = math.cos(rz), math.sin(rz); g = lambda dx, dy: (x+c*dx-s*dy, y+s*dx+c*dy)
    box(*g(0, 0), .72, 1.5, .75, .04, boisC(), rz)
    for a in (-.55, .55): box(*g(a, 0), 0, .38, .68, .72, metal() if R.random() < .5 else gris(), rz)
    for a in (-.55, .55):
        for k in range(3): box(*g(a, -.345), .08+k*.21, .34, .015, .18, metal(), rz); box(*g(a, -.36), .17+k*.21, .1, .02, .015, noir(), rz, 0)
    if crt: moniteur(*g(.05, .08), .76, rz+.1)
    dossiers(*g(-.55, .05), .76, R.randint(6, 13)); dossiers(*g(.52, -.1), .76, R.randint(2, 6))
    cyl(*g(.32, -.22), .76, .035, .09, blanc())
    for _ in range(4): box(*g(R.uniform(-.35, .2), R.uniform(-.3, -.15)), .762+R.random()*.002, .21, .29, .001, papier(), rz+R.uniform(-.5, .5), 0)
    if lampe: lampe_bureau(*g(.6, .2), .76)
def neon(x, y, z, L=1.2, e=60, rz=0, c=(.86, 1, .92)):
    box(x, y, z, L if not rz else .22, .22 if not rz else L, .05, blanc())
    for d in (-.05, .05):
        box(x if not rz else x+d, y+d if not rz else y, z-.035, L*.95 if not rz else .03, .03 if not rz else L*.95, .03, mat("tube", c, emit=7), bev=0)
    aire(x, y, z-.05, L if not rz else .2, .2 if not rz else L, e, c)
def classeur(x, y, rz=0, h=1.35):
    c, s = math.cos(rz), math.sin(rz); g = lambda dx, dy: (x+c*dx-s*dy, y+s*dx+c*dy)
    box(x, y, 0, .46, .6, h, mat("classeur", (.27, .29, .27), .45, .4, var=.2), rz)
    for k in range(4):
        box(*g(0, -.305), .05+k*h/4.15, .42, .02, h/4.5, mat("classeur2", (.33, .35, .33), .4, .4, var=.2), rz)
        box(*g(0, -.325), .05+k*h/4.15+h/7, .12, .02, .02, metal(), rz, 0); box(*g(0, -.318), .05+k*h/4.15+h/5.4, .09, .006, .035, papier(), rz, 0)

