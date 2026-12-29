#include <cstdint>
using Row=void(*)(const int*,int*);
using Block=void(*)(const int*,int*);
static_assert(sizeof(int)==4);

extern "C" void drive(int mode,Row* f,const int* desc,const int* frame,int* out,int batches){
    for(int k=0;k<batches;k++){
        const int* x=frame+(k%32)*321;
        int* y=out+(k%32)*4096;
        if(mode==0) f[0](x,y);
        else if(mode==1){
            for(int j=0;j<16;j++) f[j](x,y+256*j);
        }else{
            const int* t=desc;
            for(int j=0;j<16;j++){
                int n=*t++;
                int* dst=y+256*j;
                for(int p=0;p<256;p++) dst[p]=0;
                for(int i=0;i<n;i++){
                    const int* a=x+*t++;
                    int c=*t++;
                    for(int p=0;p<256;p++) dst[p]+=a[p]*c;
                }
            }
        }
        asm volatile(""::"r"(y):"memory");
    }
}
