#include "graphs.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <string>
#include <vector>
using U = uint64_t;
static inline void hand_box_delta(const U*x,U*y){*y=x[32]-x[0];}
static inline void hand_tent_delta(const U*x,U*y){
    U q=0;for(int j=0;j<8;j++)q+=x[j+9]-x[j];*y=q;
}
static inline void hand_dispersion(const U*x,U*y){
    U s=0,t=0;for(int j=0;j<8;j++){s+=x[j];t+=x[j]*x[j];}*y=8*t-s*s;
}
static inline void hand_haar_energy(const U*x,U*y){
    U s=0;for(int j=0;j<16;j++)s+=x[j]*x[j];*y=s*2;
}
static inline void hand_oriented_area(const U*x,U*y){
    *y=(x[2]-x[0])*(x[5]-x[1])-(x[3]-x[1])*(x[4]-x[0]);
}
template<int W,auto F>
__attribute__((noinline)) void run(const U* __restrict x,U* __restrict y,size_t n){
    for(size_t i=0;i<n;i++)F(x+i*W,y+i);
}
using Batch=void(*)(const U*,U*,size_t);
struct Job { const char* name; int width; Batch src,opt,hand; };
#include "list.h"
int main(int argc,char**argv){
    std::mt19937_64 rng(std::stoull(argv[1]));
    for(auto job:jobs){
        if(argc==3 && std::string(job.name)!=argv[2])continue;
        const size_t w=job.width;
        if(argc==3){
            U in[256],out[3];
            while(std::fread(in,sizeof(U),w,stdin)==w){
                job.src(in,out,1);job.opt(in,out+1,1);
                (job.hand?job.hand:job.src)(in,out+2,1);
                std::fwrite(out,sizeof(U),3,stdout);
            }
            break;
        }
        for(int stream=0;stream<2;stream++){
            const int n=stream?262144:128,reps=stream?1:2048;
            std::vector<U> input(w*n),expected(n),y(n);
            for(auto&x:input)x=rng();
            job.src(input.data(),expected.data(),n);
            Batch methods[]={job.src,job.opt,job.hand};
            const int count=job.hand?3:2;
            for(int trial=0;trial<13;trial++){
                for(int k=0;k<count;k++){
                    int j=(k+trial)%count;
                    std::fill(y.begin(),y.end(),0);
                    auto start=std::chrono::steady_clock::now();
                    for(int r=0;r<reps;r++){
                        methods[j](input.data(),y.data(),n);
                        asm volatile("" : : "r"(y.data()) : "memory");
                    }
                    auto dt=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
                    if(expected!=y||dt<1000)std::abort();
                    printf("%s %d %d %d %lld\n",job.name,stream,trial,j,(long long)dt);
                }
            }
        }
    }
}
