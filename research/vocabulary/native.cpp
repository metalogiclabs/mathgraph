#include <charconv>
#include <iostream>
#include <string>
int main(){
  std::string s;
  while (std::getline(std::cin,s)) {
    double d;
    auto end=s.data()+s.size();
    auto r=std::from_chars(s.data(),end,d);
    std::cout<<(r.ec==std::errc{} && r.ptr==end);
  }
}
