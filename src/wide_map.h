#ifndef WIDE_MAP_H
#define WIDE_MAP_H
/* Relative payload angle proxies, from 31 Dec loaded fixed-base holds.
 * These are not independent joint measurements. No extrapolation. */
typedef struct {unsigned pulse; float angle;} curve_node;
static const curve_node pan_curve[]={
    {1070,-59.012f},{1120,-51.542f},{1170,-44.902f},{1220,-38.471f},
    {1270,-31.690f},{1320,-23.920f},{1495,0.f},{1670,22.793f},
    {1720,28.606f},{1770,35.544f},{1820,40.470f}
};
static const curve_node tilt_curve[]={
    {1060,-63.620f},{1110,-55.688f},{1160,-48.639f},{1210,-42.075f},
    {1260,-34.248f},{1310,-27.538f},{1510,0.f},{1710,28.053f}
};
enum { W_PMIN=1120, W_PMAX=1770, W_TMIN=1110, W_TMAX=1660 };
static inline float curve_angle(const curve_node *c,unsigned n,unsigned u){
    if(u<=c[0].pulse)return c[0].angle;
    for(unsigned i=1;i<n;i++)if(u<=c[i].pulse)
        return c[i-1].angle+(c[i].angle-c[i-1].angle)*(float)(u-c[i-1].pulse)/(float)(c[i].pulse-c[i-1].pulse);
    return c[n-1].angle;
}
static inline unsigned curve_pulse(const curve_node *c,unsigned n,float a){
    if(a<=c[0].angle)return c[0].pulse;
    for(unsigned i=1;i<n;i++)if(a<=c[i].angle)
        return (unsigned)(c[i-1].pulse+.5f+(c[i].pulse-c[i-1].pulse)*(a-c[i-1].angle)/(c[i].angle-c[i-1].angle));
    return c[n-1].pulse;
}
#define PAN_N (sizeof(pan_curve)/sizeof(pan_curve[0]))
#define TILT_N (sizeof(tilt_curve)/sizeof(tilt_curve[0]))
static inline float pan_angle(unsigned u){return curve_angle(pan_curve,PAN_N,u);}
static inline float tilt_angle(unsigned u){return curve_angle(tilt_curve,TILT_N,u);}
#endif
