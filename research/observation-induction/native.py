"""Extract public code slices at build time. Do not publish upstream files."""
from pathlib import Path
from subprocess import check_output
import re
def source(repo,rev,path):
    return check_output(['curl','--retry','3','-fsSL',f'https://raw.githubusercontent.com/{repo}/{rev}/{path}']).decode()
y=source('nasa-jpl/L4YAML','27a4f1d08a76bf78a8c3f0aec951b75f4deadbf5','L4YAML/Spec/CharPredicates.lean')
p=source('nasa-jpl/PropertyKindCalculus','33faacefc880eff467f43c23ab951c962714fb17','PropertyKindCalculus/Bounds.lean')
o=source('Open-MBEE/OpenSysML','3b1ed00a080f85b4a6a8a924997cfa1c4e602860','client/opensysml/value.go')
r=source('ArduPilot/ardupilot','c48f309951ac40de8e596585094d78eda64bd524','libraries/AP_Math/AP_Math.cpp')
indicator=y.split('def isIndicatorBool',1)[1].split('\n\n',1)[0]
def body(name):
    return p.split('def '+name+' ',1)[1].split(':=',1)[1].split('\n\n',1)[0].strip().replace('b.q.magnitude','bound').replace('x.magnitude','x')
Path('Native.lean').write_text('def isIndicatorBool'+indicator+'\n'+
 'def low (bound x : Nat) := '+body('LowerBound.leb')+'\n'+
 'def high (bound x : Nat) := '+body('UpperBound.geb')+'\n'+'''
def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let v := (line.trimAscii.toString.splitOn " ").map String.toNat!
    let a := v[1]!
    let b := v[2]!
    let test := fun x => low v[3]! x && high v[4]! x
    let diff := if v[0]! == 0 then isIndicatorBool (Char.ofNat a) != isIndicatorBool (Char.ofNat b)
                else test a != test b
    IO.println (if diff then 1 else 0)
    (← IO.getStdout).flush
''')
Path('rational.go').write_text('package main\nimport ("math/big";"fmt")\n'+o[o.index('type Rational struct'):o.index('// String spells the rational')]+'''
func conv(n int64) float64 { return NewRational(big.NewRat(n,16)).Float64() }
func main() {
  var a,b int64
  for { if _,err:=fmt.Scan(&a,&b); err!=nil{return}
    if conv(a)!=conv(b){fmt.Println(1)}else{fmt.Println(0)}
  }
}
''')
def extract(sig):
    return sig+r.split(sig,1)[1].split('\n}',1)[0]+'\n}\n'
Path('heading.cpp').write_text('#include <iostream>\n'+extract('int wrap_360(const int angle)')+extract('template <typename T>\nT wrap_180(const T angle)')+'''
int main(){int a,b;while(std::cin>>a>>b)
 std::cout<<((wrap_180(a)>0)!=(wrap_180(b)>0))<<std::endl;}
''')
