#include <iostream>
#include <set>
#include <string>
int main(int argc, char** argv) {
  if (argc != 2 || std::string(argv[1]).size()!=3) return 2;
  std::string word;
  while (std::getline(std::cin,word)) {
    std::set<char> seen;
    for (char c:word) {
      if(c<'a'||c>'c') return 3;
      std::cout << seen.insert(argv[1][c-'a']).second;
    }
    std::cout << std::endl;
  }
}
