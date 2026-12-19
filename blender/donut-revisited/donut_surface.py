"""Shared parametric surface, so dough, icing and sprinkles agree in space."""
import math
import random
from mathutils import Vector

TAU = 2 * math.pi

class DonutSurface:
    def __init__(self, cfg):
        self.cfg = cfg
        rng = random.Random(cfg.SEED)
        self.phase = [rng.uniform(0, TAU) for _ in range(8)]
        self.drips = [(rng.uniform(0, TAU), rng.uniform(.26, .64), rng.uniform(.08, .17)) for _ in range(10)]
        # Slightly flattened baked dough, with enough ground clearance.
        self.z_center = cfg.MINOR_RADIUS * .94

    def point(self, u, v, icing=False):
        p = self.phase
        a = self.cfg.DOUGH_IRREGULARITY
        major = self.cfg.MAJOR_RADIUS * (1 + a*.4*math.sin(3*u+p[0]))
        variation = a*(.6*math.sin(5*u+2*v+p[1]) + .4*math.cos(7*u-3*v+p[2]))
        minor = self.cfg.MINOR_RADIUS*(1+variation)
        if icing:
            minor += .038 + .008*math.sin(4*u+v+p[3])
        r = major + minor*math.cos(v)
        z = self.z_center + .84*minor*math.sin(v) + .018*math.sin(3*u+p[4])
        return Vector((r*math.cos(u), r*math.sin(u), z))

    def bounds(self, u):
        # Smooth periodic waves and localized drips, not sharp cuts.
        p = self.phase
        drip = 0
        for centre, depth, width in self.drips:
            delta = math.atan2(math.sin(u-centre), math.cos(u-centre))
            drip += depth*math.exp(-.5*(delta/width)**2)
        outer = .22 - self.cfg.ICING_DRIP_STRENGTH*(.06 + .11*math.sin(8*u+p[5]) + drip)
        inner = math.pi + self.cfg.ICING_DRIP_STRENGTH*(.06+.13*math.sin(5*u+p[6]))
        return max(-1.22, outer), min(math.pi+.4, inner)

    def normal(self, u, v):
        h = .001
        du = self.point(u+h,v,True)-self.point(u-h,v,True)
        dv = self.point(u,v+h,True)-self.point(u,v-h,True)
        return du.cross(dv).normalized()
