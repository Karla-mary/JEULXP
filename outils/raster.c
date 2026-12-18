// Remplit une texture avec des attributs interpolés par triangle (positions 3D, etc.)
#include <math.h>
#include <string.h>
void raster(int nt,const float*uv,const float*at,int na,const int*id,int S,float*out,int*ido){
 for(int t=0;t<nt;t++){const float*u=uv+6*t;float x0=u[0]*S,y0=u[1]*S,x1=u[2]*S,y1=u[3]*S,x2=u[4]*S,y2=u[5]*S;
  float d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2); if(fabsf(d)<1e-9)continue;
  int a=fmaxf(0,floorf(fminf(x0,fminf(x1,x2))-1.5f)),b=fminf(S-1,ceilf(fmaxf(x0,fmaxf(x1,x2))+1.5f)),c=fmaxf(0,floorf(fminf(y0,fminf(y1,y2))-1.5f)),e=fminf(S-1,ceilf(fmaxf(y0,fmaxf(y1,y2))+1.5f));
  for(int y=c;y<=e;y++)for(int x=a;x<=b;x++){float px=x+.5f,py=y+.5f,l0=((y1-y2)*(px-x2)+(x2-x1)*(py-y2))/d,l1=((y2-y0)*(px-x2)+(x0-x2)*(py-y2))/d,l2=1-l0-l1;
   float m=fminf(l0,fminf(l1,l2)); int k=y*S+x; int in=m>=0; if(!in){float ex=fminf(fabsf(m*sqrtf(fabsf(d))),99); if(ex>2.f||ido[k]>=0)continue;}
   if(in||ido[k]<0){for(int j=0;j<na;j++)out[k*na+j]=l0*at[(3*t)*na+j]+l1*at[(3*t+1)*na+j]+l2*at[(3*t+2)*na+j]; ido[k]=in?id[t]:(ido[k]<0?-2-id[t]:ido[k]);}}}}
