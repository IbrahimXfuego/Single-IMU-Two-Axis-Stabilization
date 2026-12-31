"""Independent host-side translation of measured, monotonically interpolated curves."""
PAN=((1070,-59.012),(1120,-51.542),(1170,-44.902),(1220,-38.471),(1270,-31.690),(1320,-23.920),(1495,0),(1670,22.793),(1720,28.606),(1770,35.544),(1820,40.470))
TILT=((1060,-63.620),(1110,-55.688),(1160,-48.639),(1210,-42.075),(1260,-34.248),(1310,-27.538),(1510,0),(1710,28.053))
def angle(curve,u):
    if u<=curve[0][0]:return curve[0][1]
    for (x,a),(y,b) in zip(curve,curve[1:]):
        if u<=y:return a+(b-a)*(u-x)/(y-x)
    return curve[-1][1]
def wide_bounds(p,t):
    if not (1120<=p<=1770 and 1110<=t<=1660):return False
    x=375 if p<1495 else 275
    y=400 if t<1510 else 150
    return abs(p-1495)*y+abs(t-1510)*x<=x*y
