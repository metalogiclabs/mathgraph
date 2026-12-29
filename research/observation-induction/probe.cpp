// Breadth-first challenge to a constant observation. The search only sees ask.
#include <vector>
#include <iostream>
#include <cstdint>
using Word = std::vector<int>;
template<class Oracle>
void search(int k, Oracle ask) {
    std::uint64_t count=0;
    for (int depth=1; depth<=24; ++depth) {
        Word w(depth);
        while (true) {
            if (++count>650000000) { std::cout<<"unknown\n"; return; }
            if (ask(w)) {
                std::cout<<count;
                for (int x:w) std::cout<<' '<<x;
                std::cout<<'\n'; return;
            }
            int j=depth-1;
            while(j>=0 && ++w[j]==k) w[j--]=0;
            if(j<0) break;
        }
    }
    std::cout<<"unknown\n";
}
int main(){
    int n,k;
    std::cin>>n>>k;
    Word table(n*k),out(n);
    for(int &x:table) std::cin>>x;
    for(int &x:out) std::cin>>x;
    search(k,[&](const Word& w){
        int s=0;
        for(int a:w) s=table[s*k+a];
        return out[s]!=out[0];
    });
}
