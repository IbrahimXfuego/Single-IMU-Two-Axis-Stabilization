#include "eskf.h"
#include <math.h>
#include <string.h>
#define RAD 0.017453292519943295f
#define DEG (1.0f/RAD)

static float dot(const float *a,const float *b,unsigned n) {
    float v=0; for(unsigned i=0;i<n;i++) v+=a[i]*b[i]; return v;
}
static float norm(const float *a,unsigned n) {return sqrtf(dot(a,a,n));}
static bool unit(float *v,unsigned n) {
    float a=norm(v,n); if (!(a>1e-8f) || !isfinite(a)) return false;
    for(unsigned i=0;i<n;i++) v[i]/=a;
    return true;
}
static void cross(const float a[3],const float b[3],float c[3]) {
    c[0]=a[1]*b[2]-a[2]*b[1]; c[1]=a[2]*b[0]-a[0]*b[2]; c[2]=a[0]*b[1]-a[1]*b[0];
}
static void product(const float q[4],const float r[4],float out[4]) {
    float c[3]; cross(q+1,r+1,c);
    out[0]=q[0]*r[0]-dot(q+1,r+1,3);
    for(unsigned i=0;i<3;i++) out[i+1]=q[0]*r[i+1]+r[0]*q[i+1]+c[i];
}
static bool increment(float q[4],const float v[3]) {
    float a=norm(v,3), d[4], out[4], k=a>1e-8f?sinf(a*.5f)/a:.5f;
    d[0]=cosf(a*.5f);
    for(unsigned i=0;i<3;i++) d[i+1]=v[i]*k;
    product(q,d,out); memcpy(q,out,sizeof out); return unit(q,4);
}
static void rotate(const float q[4],const float v[3],float out[3]) {
    float p[4]={0,v[0],v[1],v[2]},inv[4]={q[0],-q[1],-q[2],-q[3]},tmp[4],res[4];
    product(q,p,tmp); product(tmp,inv,res); memcpy(out,res+1,3*sizeof(float));
}
static void transport(float P[6][6],float F[6][6]) {
    float A[6][6];
    for(unsigned i=0;i<6;i++) for(unsigned j=0;j<6;j++){
        float a=0;
        for(unsigned k=0;k<6;k++) a+=F[i][k]*P[k][j];
        A[i][j]=a;
    }
    for(unsigned i=0;i<6;i++) for(unsigned j=i;j<6;j++)
        P[j][i]=P[i][j]=dot(A[i],F[j],6);
}
static void eye_skew(float F[6][6],const float v[3],float k) {
    memset(F,0,36*sizeof(float)); for(unsigned i=0;i<6;i++)F[i][i]=1;
    F[0][1]=-k*v[2]; F[0][2]=k*v[1]; F[1][0]=k*v[2];
    F[1][2]=-k*v[0]; F[2][0]=-k*v[1]; F[2][1]=k*v[0];
}
static bool init(eskf_t *s,const float a[3],const float b[3]) {
    memset(s,0,sizeof(*s)); s->q[0]=1; s->g=norm(a,3);
    memcpy(s->up,a,3*sizeof(float)); memcpy(s->b,b,3*sizeof(float));
    const float z[3]={0,0,1};
    if (!unit(s->up,3)) return false;
    cross(s->up,z,s->forward); if(!unit(s->forward,3)) return false;
    cross(s->up,s->forward,s->left);
    for(unsigned i=0;i<6;i++){float v=(i<3?.2f:.05f)*RAD;s->P[i][i]=v*v;}
    return true;
}
static bool angles(const eskf_t *s,float *pan,float *tilt) {
    float f[3]; rotate(s->q,s->forward,f);
    float x=dot(f,s->forward,3),y=dot(f,s->left,3),z=dot(f,s->up,3);
    *pan=DEG*atan2f(y,x);*tilt=DEG*atan2f(z,sqrtf(x*x+y*y));
    return isfinite(*pan)&&isfinite(*tilt);
}
// Returns -1 on numerical fault, 0 on rejected gravity, 1 on accepted gravity.
static int step(eskf_t *s,const float gyro[3],const float a[3],float dt) {
    float v[3],F[6][6];
    for(unsigned i=0;i<3;i++)v[i]=(gyro[i]-s->b[i])*dt;
    if(!increment(s->q,v)) return -1;
    eye_skew(F,v,-1);
    for(unsigned i=0;i<3;i++)F[i][i+3]=-dt;
    transport(s->P,F);
    for(unsigned i=0;i<6;i++){float q=(i<3?.04f:.002f)*RAD;s->P[i][i]+=q*q*dt;}
    if(fabsf(norm(a,3)-s->g)>.04f)return 0;
    float inv[4]={s->q[0],-s->q[1],-s->q[2],-s->q[3]},h[3],z[3];
    rotate(inv,s->up,h);memcpy(z,a,sizeof z);
    if(!unit(z,3))return -1;
    if(dot(h,z,3)<.9993908270190958f)return 0;
    float t[3],d[3],ref[3]={0,0,1},dx[6]={0};
    if(fabsf(h[2])>=.9f){ref[0]=1;ref[2]=0;}
    cross(h,ref,t);if(!unit(t,3))return -1;
    for(unsigned pass=0;pass<2;pass++) {
        if(!pass)memcpy(d,t,sizeof d);else cross(h,t,d);
        float H[6]={0},u[6],res[3];
        cross(d,h,H);
        for(unsigned i=0;i<6;i++)u[i]=dot(s->P[i],H,6);
        float r=.35f*RAD,S=dot(H,u,6)+r*r;
        if(!(S>0)||!isfinite(S))return -1;
        for(unsigned i=0;i<3;i++)res[i]=z[i]-h[i];
        float innovation=dot(d,res,3)-dot(H,dx,6);
        for(unsigned i=0;i<6;i++)dx[i]+=u[i]*innovation/S;
        for(unsigned i=0;i<6;i++)for(unsigned j=i;j<6;j++)
            s->P[j][i]=s->P[i][j]=s->P[i][j]-u[i]*u[j]/S;
    }
    if(!increment(s->q,dx))return -1;
    for(unsigned i=0;i<3;i++)s->b[i]+=dx[i+3];
    eye_skew(F,dx,-.5f);
    transport(s->P,F);
    for(unsigned i=0;i<6;i++)if(!isfinite(s->P[i][i])||s->P[i][i]<0)return -1;
    return 1;
}
void observer_reset(observer_t *s){memset(s,0,sizeof(*s));}
// 0 zeroing, 1 valid estimate, -1 latched fault until explicit reset.
int observer_sample(observer_t *s,const int16_t c[7],uint32_t dt_us,float *pan,float *tilt,int *used){
    *pan=*tilt=0;*used=0;
    if(s->fault)return -1;
    if((s->n||s->ready)?(!dt_us||dt_us>50000u):dt_us!=0)goto fail;
    for(unsigned i=0;i<6;i++)if(c[i]<=-32767||c[i]>=32767)goto fail;
    const float off[3]={.01222773145f,.00592987238f,.14292992601f},sc[3]={1.01052294818f,1.00602496086f,1.00972669993f};
    float a[3],g[3];
    for(unsigned i=0;i<3;i++){a[i]=(c[i]/16384.f-off[i])*sc[i];g[i]=c[i+3]*(RAD/131.f);}
    if(!s->ready){
        s->elapsed+=dt_us;++s->n;
        for(unsigned i=0;i<6;i++){
            float x=i<3?a[i]:g[i-3],delta=x-s->mean[i];
            s->mean[i]+=delta/s->n;s->m2[i]+=delta*(x-s->mean[i]);
        }
        if(s->elapsed<3000000u)return 0;
        float mag=norm(s->mean,3);
        if(!(mag>.9f&&mag<1.1f)||sqrtf(s->mean[0]*s->mean[0]+s->mean[1]*s->mean[1])<.85f)goto fail;
        for(unsigned i=0;i<6;i++){
            float lim=i<3?.015f:.7f*RAD;
            if(s->m2[i]/s->n>lim*lim||(i>=3&&fabsf(s->mean[i])>4*RAD))goto fail;
        }
        if(!init(&s->f,s->mean,s->mean+3))goto fail;
        memcpy(s->last_g,g,sizeof g);s->ready=true;return 1;
    }
    float mid[3];for(unsigned i=0;i<3;i++)mid[i]=.5f*(g[i]+s->last_g[i]);
    memcpy(s->last_g,g,sizeof g);
    *used=step(&s->f,mid,a,dt_us*1e-6f);
    if(*used<0||!angles(&s->f,pan,tilt))goto fail;
    return 1;
fail:
    s->fault=true;*pan=*tilt=0;*used=0;return -1;
}
