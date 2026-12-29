#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
#include "reference.h"
#include "compiled.h"
using Byte=uint8_t;
using Fn=void(*)(const Byte*,Byte*,int);
template<int N,int M,int K,int I>
__attribute__((noinline)) void batch(const Byte* __restrict in,Byte* __restrict out,int rows){
    for(int r=0;r<rows;r++){
        const Byte *x=in+r*N;
        Byte *y=out+r*M;
        if constexpr(K==0) interpolate(x,N,y,M);
        else {
#include "calls.h"
        }
    }
}
struct Job{int n,m; Fn methods[3];};
#include "instances.h"
int main(int argc,char** argv){
    std::mt19937_64 random(std::stoull(argv[1],nullptr,16));
    std::ofstream checks("checks.bin",std::ios::binary);
    int order[100];
    for(int i=0;i<100;++i)order[i]=i;
    std::shuffle(order,order+100,random);
    for(auto i:order){
        auto& job=jobs[i];
        constexpr int count=4096;
        std::vector<Byte> in(job.n*count),ref(job.m*count),out(job.m*count);
        for(auto& x:in)x=random();
        for(int r=0;r<256;r++)for(int j=0;j<job.n;j++)in[r*job.n+j]=r;
        for(int r=256;r<512;r++)for(int j=0;j<job.n;j++)in[r*job.n+j]=(random()&1)?255:0;
        job.methods[0](in.data(),ref.data(),count);
        checks.put(static_cast<char>(i));
        checks.write((char*)in.data(),in.size());
        checks.write((char*)ref.data(),ref.size());
        for(int k=1;k<3;k++){
            job.methods[k](in.data(),out.data(),count);
            if(out!=ref)return 2;
        }
        for(auto n:{128,count}){
            int reps=16384/n;
            for(int t=0;t<=12;t++){
                for(int k=0;k<3;k++){
                    int m=(t+k)%3;
                    std::fill(out.begin(),out.end(),0);
                    auto begin=std::chrono::steady_clock::now();
                    for(int r=0;r<reps;r++){
                        job.methods[m](in.data()+(count-n)*job.n,out.data(),n);
                        asm volatile(""::"r"(out.data()):"memory");
                    }
                    auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
                    if(ns<1000||!std::equal(out.begin(),out.begin()+n*job.m,ref.end()-n*job.m))return 3;
                    std::cout<<i<<' '<<n<<' '<<t<<' '<<m<<' '<<ns<<'\n';
                }
            }
        }
    }
}
