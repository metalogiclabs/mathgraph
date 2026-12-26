// Independently invoke the linked functions from reset for each word.
#include <cstdint>
#include <cstdio>
#include <string>
#include <iostream>

extern "C" {
uint32_t advance_bit(uint32_t, uint32_t);
uint32_t decision(uint32_t, uint32_t);
extern unsigned char begin_step[], end_step[], begin_output[], end_output[];
}

static void show(unsigned char* a, unsigned char* b) {
    for (; a != b; ++a) std::printf("%02x", unsigned(*a));
    std::puts("");
}
int main(int argc, char** argv) {
    if (argc==2 && std::string(argv[1])=="image") {
        show(begin_step,end_step);
        show(begin_output,end_output);
        return 0;
    }
    if (argc==2) {
        unsigned n=std::stoul(argv[1]);
        if (n>20) return 2;
        for (unsigned i=1;i<(2u<<n);i++) {
            uint32_t s=0;
            for (int j=30-__builtin_clz(i); j>=0; --j)
                s=advance_bit(s,(i>>j)&1);
            std::putchar(decision(s,0)?'1':'0');
        }
        return 0;
    }
    std::string w;
    while (std::getline(std::cin,w)) {
        uint32_t s=0;
        for (char c:w) {
            if (c!='0' && c!='1') return 2;
            s=advance_bit(s,c-'0');
        }
        std::cout << (decision(s,0)!=0) << std::endl;
    }
}
