import Bridge
open Switch
set_option maxRecDepth 4096
set_option maxHeartbeats 12000000
def edges0 : List Nat := [0, 0, 0, 0, 8, 3281, 512, 256, 0, 0, 0, 0]
def e0 : Slice := ⟨edges0,782,[1],[1],[1]⟩
theorem cert0 : valid e0 false false false := by decide +kernel
theorem model0 : choose false false false = Family.finite := rfl
def e1 : Slice := ⟨edges0,782,[2],[2],[2]⟩
theorem cert1 : valid e1 false false false := by decide +kernel
theorem model1 : choose false false false = Family.finite := rfl
def e2 : Slice := ⟨edges0,782,[3],[4],[4]⟩
theorem cert2 : valid e2 true false false := by decide +kernel
theorem model2 : choose true false false = Family.finite := rfl
def e3 : Slice := ⟨edges0,782,[4, 3],[5],[5]⟩
theorem cert3 : valid e3 true false false := by decide +kernel
theorem model3 : choose true false false = Family.finite := rfl
def e4 : Slice := ⟨edges0,782,[5, 4, 3],[5],[5]⟩
theorem cert4 : valid e4 false false false := by decide +kernel
theorem model4 : choose false false false = Family.finite := rfl
def e5 : Slice := ⟨edges0,782,[6, 9],[5],[5]⟩
theorem cert5 : valid e5 true false false := by decide +kernel
theorem model5 : choose true false false = Family.finite := rfl
def e6 : Slice := ⟨edges0,782,[7, 8],[5],[5]⟩
theorem cert6 : valid e6 true false false := by decide +kernel
theorem model6 : choose true false false = Family.finite := rfl
def e7 : Slice := ⟨edges0,782,[8],[7],[7]⟩
theorem cert7 : valid e7 true false false := by decide +kernel
theorem model7 : choose true false false = Family.finite := rfl
def e8 : Slice := ⟨edges0,782,[9],[6],[6]⟩
theorem cert8 : valid e8 true false false := by decide +kernel
theorem model8 : choose true false false = Family.finite := rfl
def edges9 : List Nat := [8192, 64, 0, 1, 0, 16, 0, 0, 128, 1, 512, 1, 2048, 0, 1, 8, 0, 1, 131072, 0, 0]
def e9 : Slice := ⟨edges9,898260,[0, 13],[3],[3]⟩
theorem cert9 : valid e9 true false false := by decide +kernel
theorem model9 : choose true false false = Family.finite := rfl
def e10 : Slice := ⟨edges9,898260,[1, 6],[1],[1]⟩
theorem cert10 : valid e10 false false false := by decide +kernel
theorem model10 : choose false false false = Family.finite := rfl
def e11 : Slice := ⟨edges9,898260,[2],[2],[2]⟩
theorem cert11 : valid e11 false false false := by decide +kernel
theorem model11 : choose false false false = Family.finite := rfl
def e12 : Slice := ⟨edges9,898260,[3, 0, 13],[15],[15]⟩
theorem cert12 : valid e12 true false false := by decide +kernel
theorem model12 : choose true false false = Family.finite := rfl
def e13 : Slice := ⟨edges9,898260,[4],[5],[5]⟩
theorem cert13 : valid e13 true false false := by decide +kernel
theorem model13 : choose true false false = Family.finite := rfl
def e14 : Slice := ⟨edges9,898260,[5, 4],[5],[5]⟩
theorem cert14 : valid e14 false false false := by decide +kernel
theorem model14 : choose false false false = Family.finite := rfl
def e15 : Slice := ⟨edges9,898260,[6],[1],[1]⟩
theorem cert15 : valid e15 true false false := by decide +kernel
theorem model15 : choose true false false = Family.finite := rfl
def e16 : Slice := ⟨edges9,898260,[7],[8],[8]⟩
theorem cert16 : valid e16 true false false := by decide +kernel
theorem model16 : choose true false false = Family.finite := rfl
def e17 : Slice := ⟨edges9,898260,[8, 7],[8],[8]⟩
theorem cert17 : valid e17 false false false := by decide +kernel
theorem model17 : choose false false false = Family.finite := rfl
def e18 : Slice := ⟨edges9,898260,[9, 0, 13],[10],[10]⟩
theorem cert18 : valid e18 true false false := by decide +kernel
theorem model18 : choose true false false = Family.finite := rfl
def e19 : Slice := ⟨edges9,898260,[10],[10],[10]⟩
theorem cert19 : valid e19 false false false := by decide +kernel
theorem model19 : choose false false false = Family.finite := rfl
def e20 : Slice := ⟨edges9,898260,[11, 0, 13],[12],[12]⟩
theorem cert20 : valid e20 true false false := by decide +kernel
theorem model20 : choose true false false = Family.finite := rfl
def e21 : Slice := ⟨edges9,898260,[12],[12],[12]⟩
theorem cert21 : valid e21 false false false := by decide +kernel
theorem model21 : choose false false false = Family.finite := rfl
def e22 : Slice := ⟨edges9,898260,[13],[0],[0]⟩
theorem cert22 : valid e22 true false false := by decide +kernel
theorem model22 : choose true false false = Family.finite := rfl
def e23 : Slice := ⟨edges9,898260,[14, 0, 13],[14],[14]⟩
theorem cert23 : valid e23 false false false := by decide +kernel
theorem model23 : choose false false false = Family.finite := rfl
def e24 : Slice := ⟨edges9,898260,[15],[15],[15]⟩
theorem cert24 : valid e24 false false false := by decide +kernel
theorem model24 : choose false false false = Family.finite := rfl
def e25 : Slice := ⟨edges9,898260,[16],[16],[16]⟩
theorem cert25 : valid e25 false false false := by decide +kernel
theorem model25 : choose false false false = Family.finite := rfl
def e26 : Slice := ⟨edges9,898260,[17, 0, 13],[18],[18]⟩
theorem cert26 : valid e26 true false false := by decide +kernel
theorem model26 : choose true false false = Family.finite := rfl
def e27 : Slice := ⟨edges9,898260,[18],[18],[18]⟩
theorem cert27 : valid e27 false false false := by decide +kernel
theorem model27 : choose false false false = Family.finite := rfl
def e28 : Slice := ⟨edges9,898260,[19],[19],[19]⟩
theorem cert28 : valid e28 false false false := by decide +kernel
theorem model28 : choose false false false = Family.finite := rfl
def edges29 : List Nat := [0, 0, 0, 0, 536871936, 134217728, 128, 0, 2420216067738636181307655, 2417854253709579526340609, 1649267441664, 1649267441664, 1649267441664, 0, 32768, 0, 0, 67108928, 0, 2364138027201866498311, 4835703278458516765933632, 0, 2097152, 0, 33554432, 0, 0, 144115188075855872, 29203137390747921854513168, 4835703280710316646727744, 0, 0, 0, 64, 0, 64, 274877906944, 274877906944, 64, 2251799813685312, 4835703280710316512510016, 0, 64, 590295810358705651712, 0, 0, 2251799889182784, 2251799880794176, 0, 4835703278458516765933632, 67108928, 0, 0, 2305983746702573825, 2417854251457779712655361, 0, 2251799880794112, 0, 0, 0, 2305983746702573824, 4835703280710316579618880, 9223372036854775808, 0, 1512633022840276254720, 590295810358705651712, 0, 0, 590295810358705651712, 73786976294838206464, 0, 0, 0, 0, 0, 605984766202191718383616, 0, 3312766103218377095381255, 0, 0, 2251799813685248, 0, 144115188075855872, 144115188075855872, 22806696097425708424888711, 2251799813685312]
def e29 : Slice := ⟨edges29,77368890695314997271045064,[3],[3],[3]⟩
theorem cert29 : valid e29 false false false := by decide +kernel
theorem model29 : choose false false false = Family.finite := rfl
def e30 : Slice := ⟨edges29,77368890695314997271045064,[4, 29],[28],[28]⟩
theorem cert30 : valid e30 true false false := by decide +kernel
theorem model30 : choose true false false = Family.finite := rfl
def e31 : Slice := ⟨edges29,77368890695314997271045064,[5, 27],[5],[5]⟩
theorem cert31 : valid e31 false false false := by decide +kernel
theorem model31 : choose false false false = Family.finite := rfl
def e32 : Slice := ⟨edges29,77368890695314997271045064,[6],[17],[17]⟩
theorem cert32 : valid e32 true false false := by decide +kernel
theorem model32 : choose true false false = Family.finite := rfl
def e33 : Slice := ⟨edges29,77368890695314997271045064,[7],[6],[6]⟩
theorem cert33 : valid e33 true false false := by decide +kernel
theorem model33 : choose true false false = Family.finite := rfl
def e34 : Slice := ⟨edges29,77368890695314997271045064,[8],[8],[8]⟩
theorem cert34 : valid e34 true true false := by decide +kernel
theorem model34 : choose true true false = Family.counter := rfl
def e35 : Slice := ⟨edges29,77368890695314997271045064,[8],[8, 8, 19],[8, 19, 8]⟩
theorem cert35 : valid e35 true true true := by decide +kernel
theorem model35 : choose true true true = Family.stack := rfl
def e36 : Slice := ⟨edges29,77368890695314997271045064,[9],[9],[9]⟩
theorem cert36 : valid e36 false false false := by decide +kernel
theorem model36 : choose false false false = Family.finite := rfl
def e37 : Slice := ⟨edges29,77368890695314997271045064,[10, 39],[4],[4]⟩
theorem cert37 : valid e37 true false false := by decide +kernel
theorem model37 : choose true false false = Family.finite := rfl
def e38 : Slice := ⟨edges29,77368890695314997271045064,[11, 39],[11],[11]⟩
theorem cert38 : valid e38 false false false := by decide +kernel
theorem model38 : choose false false false = Family.finite := rfl
def e39 : Slice := ⟨edges29,77368890695314997271045064,[12, 39],[12],[12]⟩
theorem cert39 : valid e39 false false false := by decide +kernel
theorem model39 : choose false false false = Family.finite := rfl
def e40 : Slice := ⟨edges29,77368890695314997271045064,[13],[13],[13]⟩
theorem cert40 : valid e40 false false false := by decide +kernel
theorem model40 : choose false false false = Family.finite := rfl
def e41 : Slice := ⟨edges29,77368890695314997271045064,[14, 15],[28],[28]⟩
theorem cert41 : valid e41 true false false := by decide +kernel
theorem model41 : choose true false false = Family.finite := rfl
def e42 : Slice := ⟨edges29,77368890695314997271045064,[15],[14],[14]⟩
theorem cert42 : valid e42 true false false := by decide +kernel
theorem model42 : choose true false false = Family.finite := rfl
def e43 : Slice := ⟨edges29,77368890695314997271045064,[16],[16],[16]⟩
theorem cert43 : valid e43 false false false := by decide +kernel
theorem model43 : choose false false false = Family.finite := rfl
def e44 : Slice := ⟨edges29,77368890695314997271045064,[17],[17],[17]⟩
theorem cert44 : valid e44 false false false := by decide +kernel
theorem model44 : choose false false false = Family.finite := rfl
def e45 : Slice := ⟨edges29,77368890695314997271045064,[18],[18],[18]⟩
theorem cert45 : valid e45 false false false := by decide +kernel
theorem model45 : choose false false false = Family.finite := rfl
def e46 : Slice := ⟨edges29,77368890695314997271045064,[19],[19, 8],[19, 8]⟩
theorem cert46 : valid e46 true true false := by decide +kernel
theorem model46 : choose true true false = Family.counter := rfl
def e47 : Slice := ⟨edges29,77368890695314997271045064,[19],[19, 8, 19],[19, 19, 8]⟩
theorem cert47 : valid e47 true true true := by decide +kernel
theorem model47 : choose true true true = Family.stack := rfl
def e48 : Slice := ⟨edges29,77368890695314997271045064,[20],[20],[20]⟩
theorem cert48 : valid e48 false false false := by decide +kernel
theorem model48 : choose false false false = Family.finite := rfl
def e49 : Slice := ⟨edges29,77368890695314997271045064,[21],[22],[22]⟩
theorem cert49 : valid e49 true false false := by decide +kernel
theorem model49 : choose true false false = Family.finite := rfl
def e50 : Slice := ⟨edges29,77368890695314997271045064,[22],[28],[28]⟩
theorem cert50 : valid e50 true false false := by decide +kernel
theorem model50 : choose true false false = Family.finite := rfl
def e51 : Slice := ⟨edges29,77368890695314997271045064,[23],[46],[46]⟩
theorem cert51 : valid e51 true false false := by decide +kernel
theorem model51 : choose true false false = Family.finite := rfl
def e52 : Slice := ⟨edges29,77368890695314997271045064,[24],[28],[28]⟩
theorem cert52 : valid e52 true false false := by decide +kernel
theorem model52 : choose true false false = Family.finite := rfl
def e53 : Slice := ⟨edges29,77368890695314997271045064,[25],[24],[24]⟩
theorem cert53 : valid e53 true false false := by decide +kernel
theorem model53 : choose true false false = Family.finite := rfl
def e54 : Slice := ⟨edges29,77368890695314997271045064,[26],[17],[17]⟩
theorem cert54 : valid e54 true false false := by decide +kernel
theorem model54 : choose true false false = Family.finite := rfl
def e55 : Slice := ⟨edges29,77368890695314997271045064,[27],[5],[5]⟩
theorem cert55 : valid e55 true false false := by decide +kernel
theorem model55 : choose true false false = Family.finite := rfl
def e56 : Slice := ⟨edges29,77368890695314997271045064,[28],[28],[28]⟩
theorem cert56 : valid e56 false false false := by decide +kernel
theorem model56 : choose false false false = Family.finite := rfl
def e57 : Slice := ⟨edges29,77368890695314997271045064,[29],[4],[4]⟩
theorem cert57 : valid e57 true false false := by decide +kernel
theorem model57 : choose true false false = Family.finite := rfl
def e58 : Slice := ⟨edges29,77368890695314997271045064,[31],[28],[28]⟩
theorem cert58 : valid e58 true false false := by decide +kernel
theorem model58 : choose true false false = Family.finite := rfl
def e59 : Slice := ⟨edges29,77368890695314997271045064,[32],[28],[28]⟩
theorem cert59 : valid e59 true false false := by decide +kernel
theorem model59 : choose true false false = Family.finite := rfl
def e60 : Slice := ⟨edges29,77368890695314997271045064,[33],[33],[33]⟩
theorem cert60 : valid e60 false false false := by decide +kernel
theorem model60 : choose false false false = Family.finite := rfl
def e61 : Slice := ⟨edges29,77368890695314997271045064,[35],[35],[35]⟩
theorem cert61 : valid e61 false false false := by decide +kernel
theorem model61 : choose false false false = Family.finite := rfl
def e62 : Slice := ⟨edges29,77368890695314997271045064,[36, 38],[36],[36]⟩
theorem cert62 : valid e62 false false false := by decide +kernel
theorem model62 : choose false false false = Family.finite := rfl
def e63 : Slice := ⟨edges29,77368890695314997271045064,[37, 38],[28],[28]⟩
theorem cert63 : valid e63 true false false := by decide +kernel
theorem model63 : choose true false false = Family.finite := rfl
def e64 : Slice := ⟨edges29,77368890695314997271045064,[38],[36],[36]⟩
theorem cert64 : valid e64 true false false := by decide +kernel
theorem model64 : choose true false false = Family.finite := rfl
def e65 : Slice := ⟨edges29,77368890695314997271045064,[39],[10],[10]⟩
theorem cert65 : valid e65 true false false := by decide +kernel
theorem model65 : choose true false false = Family.finite := rfl
def e66 : Slice := ⟨edges29,77368890695314997271045064,[40],[10],[10]⟩
theorem cert66 : valid e66 true false false := by decide +kernel
theorem model66 : choose true false false = Family.finite := rfl
def e67 : Slice := ⟨edges29,77368890695314997271045064,[42],[42],[42]⟩
theorem cert67 : valid e67 false false false := by decide +kernel
theorem model67 : choose false false false = Family.finite := rfl
def e68 : Slice := ⟨edges29,77368890695314997271045064,[43],[64],[64]⟩
theorem cert68 : valid e68 true false false := by decide +kernel
theorem model68 : choose true false false = Family.finite := rfl
def e69 : Slice := ⟨edges29,77368890695314997271045064,[44],[44],[44]⟩
theorem cert69 : valid e69 false false false := by decide +kernel
theorem model69 : choose false false false = Family.finite := rfl
def e70 : Slice := ⟨edges29,77368890695314997271045064,[46],[46],[46]⟩
theorem cert70 : valid e70 false false false := by decide +kernel
theorem model70 : choose false false false = Family.finite := rfl
def e71 : Slice := ⟨edges29,77368890695314997271045064,[47],[9],[9]⟩
theorem cert71 : valid e71 true false false := by decide +kernel
theorem model71 : choose true false false = Family.finite := rfl
def e72 : Slice := ⟨edges29,77368890695314997271045064,[49],[49],[49]⟩
theorem cert72 : valid e72 false false false := by decide +kernel
theorem model72 : choose false false false = Family.finite := rfl
def e73 : Slice := ⟨edges29,77368890695314997271045064,[50],[50],[50]⟩
theorem cert73 : valid e73 false false false := by decide +kernel
theorem model73 : choose false false false = Family.finite := rfl
def e74 : Slice := ⟨edges29,77368890695314997271045064,[51],[9],[9]⟩
theorem cert74 : valid e74 true false false := by decide +kernel
theorem model74 : choose true false false = Family.finite := rfl
def e75 : Slice := ⟨edges29,77368890695314997271045064,[52],[52],[52]⟩
theorem cert75 : valid e75 false false false := by decide +kernel
theorem model75 : choose false false false = Family.finite := rfl
def e76 : Slice := ⟨edges29,77368890695314997271045064,[53],[53],[53]⟩
theorem cert76 : valid e76 false false false := by decide +kernel
theorem model76 : choose false false false = Family.finite := rfl
def e77 : Slice := ⟨edges29,77368890695314997271045064,[54],[54],[54]⟩
theorem cert77 : valid e77 true true false := by decide +kernel
theorem model77 : choose true true false = Family.counter := rfl
def e78 : Slice := ⟨edges29,77368890695314997271045064,[55],[55],[55]⟩
theorem cert78 : valid e78 false false false := by decide +kernel
theorem model78 : choose false false false = Family.finite := rfl
def e79 : Slice := ⟨edges29,77368890695314997271045064,[56],[56],[56]⟩
theorem cert79 : valid e79 false false false := by decide +kernel
theorem model79 : choose false false false = Family.finite := rfl
def e80 : Slice := ⟨edges29,77368890695314997271045064,[57],[27],[27]⟩
theorem cert80 : valid e80 true false false := by decide +kernel
theorem model80 : choose true false false = Family.finite := rfl
def e81 : Slice := ⟨edges29,77368890695314997271045064,[58],[9],[9]⟩
theorem cert81 : valid e81 true false false := by decide +kernel
theorem model81 : choose true false false = Family.finite := rfl
def e82 : Slice := ⟨edges29,77368890695314997271045064,[60],[60],[60]⟩
theorem cert82 : valid e82 false false false := by decide +kernel
theorem model82 : choose false false false = Family.finite := rfl
def e83 : Slice := ⟨edges29,77368890695314997271045064,[61],[9],[9]⟩
theorem cert83 : valid e83 true false false := by decide +kernel
theorem model83 : choose true false false = Family.finite := rfl
def e84 : Slice := ⟨edges29,77368890695314997271045064,[62],[28],[28]⟩
theorem cert84 : valid e84 true false false := by decide +kernel
theorem model84 : choose true false false = Family.finite := rfl
def e85 : Slice := ⟨edges29,77368890695314997271045064,[63],[62],[62]⟩
theorem cert85 : valid e85 true false false := by decide +kernel
theorem model85 : choose true false false = Family.finite := rfl
def e86 : Slice := ⟨edges29,77368890695314997271045064,[64],[28],[28]⟩
theorem cert86 : valid e86 true false false := by decide +kernel
theorem model86 : choose true false false = Family.finite := rfl
def e87 : Slice := ⟨edges29,77368890695314997271045064,[65],[64],[64]⟩
theorem cert87 : valid e87 true false false := by decide +kernel
theorem model87 : choose true false false = Family.finite := rfl
def e88 : Slice := ⟨edges29,77368890695314997271045064,[66],[69],[69]⟩
theorem cert88 : valid e88 true false false := by decide +kernel
theorem model88 : choose true false false = Family.finite := rfl
def e89 : Slice := ⟨edges29,77368890695314997271045064,[67],[67],[67]⟩
theorem cert89 : valid e89 false false false := by decide +kernel
theorem model89 : choose false false false = Family.finite := rfl
def e90 : Slice := ⟨edges29,77368890695314997271045064,[68],[64],[64]⟩
theorem cert90 : valid e90 true false false := by decide +kernel
theorem model90 : choose true false false = Family.finite := rfl
def e91 : Slice := ⟨edges29,77368890695314997271045064,[69],[43],[43]⟩
theorem cert91 : valid e91 true false false := by decide +kernel
theorem model91 : choose true false false = Family.finite := rfl
def e92 : Slice := ⟨edges29,77368890695314997271045064,[70],[64],[64]⟩
theorem cert92 : valid e92 true false false := by decide +kernel
theorem model92 : choose true false false = Family.finite := rfl
def e93 : Slice := ⟨edges29,77368890695314997271045064,[72],[72],[72]⟩
theorem cert93 : valid e93 false false false := by decide +kernel
theorem model93 : choose false false false = Family.finite := rfl
def e94 : Slice := ⟨edges29,77368890695314997271045064,[73],[73],[73]⟩
theorem cert94 : valid e94 false false false := by decide +kernel
theorem model94 : choose false false false = Family.finite := rfl
def e95 : Slice := ⟨edges29,77368890695314997271045064,[74],[74],[74]⟩
theorem cert95 : valid e95 false false false := by decide +kernel
theorem model95 : choose false false false = Family.finite := rfl
def e96 : Slice := ⟨edges29,77368890695314997271045064,[75],[28],[28]⟩
theorem cert96 : valid e96 true false false := by decide +kernel
theorem model96 : choose true false false = Family.finite := rfl
def e97 : Slice := ⟨edges29,77368890695314997271045064,[76],[76],[76]⟩
theorem cert97 : valid e97 false false false := by decide +kernel
theorem model97 : choose false false false = Family.finite := rfl
def e98 : Slice := ⟨edges29,77368890695314997271045064,[77],[77],[77]⟩
theorem cert98 : valid e98 true true false := by decide +kernel
theorem model98 : choose true true false = Family.counter := rfl
def e99 : Slice := ⟨edges29,77368890695314997271045064,[78],[78],[78]⟩
theorem cert99 : valid e99 false false false := by decide +kernel
theorem model99 : choose false false false = Family.finite := rfl
def e100 : Slice := ⟨edges29,77368890695314997271045064,[79],[75],[75]⟩
theorem cert100 : valid e100 true false false := by decide +kernel
theorem model100 : choose true false false = Family.finite := rfl
def e101 : Slice := ⟨edges29,77368890695314997271045064,[80],[80],[80]⟩
theorem cert101 : valid e101 false false false := by decide +kernel
theorem model101 : choose false false false = Family.finite := rfl
def e102 : Slice := ⟨edges29,77368890695314997271045064,[81],[9],[9]⟩
theorem cert102 : valid e102 true false false := by decide +kernel
theorem model102 : choose true false false = Family.finite := rfl
def e103 : Slice := ⟨edges29,77368890695314997271045064,[82],[20],[20]⟩
theorem cert103 : valid e103 true false false := by decide +kernel
theorem model103 : choose true false false = Family.finite := rfl
def e104 : Slice := ⟨edges29,77368890695314997271045064,[83],[28],[28]⟩
theorem cert104 : valid e104 true false false := by decide +kernel
theorem model104 : choose true false false = Family.finite := rfl
def e105 : Slice := ⟨edges29,77368890695314997271045064,[84],[84],[84]⟩
theorem cert105 : valid e105 true true false := by decide +kernel
theorem model105 : choose true true false = Family.counter := rfl
def e106 : Slice := ⟨edges29,77368890695314997271045064,[85],[85],[85]⟩
theorem cert106 : valid e106 false false false := by decide +kernel
theorem model106 : choose false false false = Family.finite := rfl
def edges107 : List Nat := [0, 1108357700, 0, 5259268, 1048576, 623181850, 1048832, 0, 1048576, 135397380, 524288, 1024, 1048576, 1048576, 1048576, 0, 1064964, 0, 1048576, 0, 0, 1048640, 1048576, 128, 0, 1048576, 5259268, 0, 0, 1048576, 1052672]
def e107 : Slice := ⟨edges107,2147482623,[0],[0],[0]⟩
theorem cert107 : valid e107 false false false := by decide +kernel
theorem model107 : choose false false false = Family.finite := rfl
def e108 : Slice := ⟨edges107,2147482623,[1],[5],[5]⟩
theorem cert108 : valid e108 true false false := by decide +kernel
theorem model108 : choose true false false = Family.finite := rfl
def e109 : Slice := ⟨edges107,2147482623,[2],[1],[1]⟩
theorem cert109 : valid e109 true false false := by decide +kernel
theorem model109 : choose true false false = Family.finite := rfl
def e110 : Slice := ⟨edges107,2147482623,[3],[5],[5]⟩
theorem cert110 : valid e110 true false false := by decide +kernel
theorem model110 : choose true false false = Family.finite := rfl
def e111 : Slice := ⟨edges107,2147482623,[4],[5],[5]⟩
theorem cert111 : valid e111 true false false := by decide +kernel
theorem model111 : choose true false false = Family.finite := rfl
def e112 : Slice := ⟨edges107,2147482623,[5],[5],[5]⟩
theorem cert112 : valid e112 false false false := by decide +kernel
theorem model112 : choose false false false = Family.finite := rfl
def e113 : Slice := ⟨edges107,2147482623,[6],[1],[1]⟩
theorem cert113 : valid e113 true false false := by decide +kernel
theorem model113 : choose true false false = Family.finite := rfl
def e114 : Slice := ⟨edges107,2147482623,[7],[23],[23]⟩
theorem cert114 : valid e114 true false false := by decide +kernel
theorem model114 : choose true false false = Family.finite := rfl
def e115 : Slice := ⟨edges107,2147482623,[8],[6],[6]⟩
theorem cert115 : valid e115 true false false := by decide +kernel
theorem model115 : choose true false false = Family.finite := rfl
def e116 : Slice := ⟨edges107,2147482623,[9],[1],[1]⟩
theorem cert116 : valid e116 true false false := by decide +kernel
theorem model116 : choose true false false = Family.finite := rfl
def e117 : Slice := ⟨edges107,2147482623,[10, 19],[11],[11]⟩
theorem cert117 : valid e117 true false false := by decide +kernel
theorem model117 : choose true false false = Family.finite := rfl
def e118 : Slice := ⟨edges107,2147482623,[11],[11],[11]⟩
theorem cert118 : valid e118 false false false := by decide +kernel
theorem model118 : choose false false false = Family.finite := rfl
def e119 : Slice := ⟨edges107,2147482623,[12],[1],[1]⟩
theorem cert119 : valid e119 true false false := by decide +kernel
theorem model119 : choose true false false = Family.finite := rfl
def e120 : Slice := ⟨edges107,2147482623,[13],[1],[1]⟩
theorem cert120 : valid e120 true false false := by decide +kernel
theorem model120 : choose true false false = Family.finite := rfl
def e121 : Slice := ⟨edges107,2147482623,[14],[3],[3]⟩
theorem cert121 : valid e121 true false false := by decide +kernel
theorem model121 : choose true false false = Family.finite := rfl
def e122 : Slice := ⟨edges107,2147482623,[15],[15],[15]⟩
theorem cert122 : valid e122 false false false := by decide +kernel
theorem model122 : choose false false false = Family.finite := rfl
def e123 : Slice := ⟨edges107,2147482623,[16],[5],[5]⟩
theorem cert123 : valid e123 true false false := by decide +kernel
theorem model123 : choose true false false = Family.finite := rfl
def e124 : Slice := ⟨edges107,2147482623,[17],[9],[9]⟩
theorem cert124 : valid e124 true false false := by decide +kernel
theorem model124 : choose true false false = Family.finite := rfl
def e125 : Slice := ⟨edges107,2147482623,[18],[5],[5]⟩
theorem cert125 : valid e125 true false false := by decide +kernel
theorem model125 : choose true false false = Family.finite := rfl
def e126 : Slice := ⟨edges107,2147482623,[19],[10],[10]⟩
theorem cert126 : valid e126 true false false := by decide +kernel
theorem model126 : choose true false false = Family.finite := rfl
def e127 : Slice := ⟨edges107,2147482623,[20],[1],[1]⟩
theorem cert127 : valid e127 true false false := by decide +kernel
theorem model127 : choose true false false = Family.finite := rfl
def e128 : Slice := ⟨edges107,2147482623,[21],[5],[5]⟩
theorem cert128 : valid e128 true false false := by decide +kernel
theorem model128 : choose true false false = Family.finite := rfl
def e129 : Slice := ⟨edges107,2147482623,[22],[3],[3]⟩
theorem cert129 : valid e129 true false false := by decide +kernel
theorem model129 : choose true false false = Family.finite := rfl
def e130 : Slice := ⟨edges107,2147482623,[23],[23],[23]⟩
theorem cert130 : valid e130 false false false := by decide +kernel
theorem model130 : choose false false false = Family.finite := rfl
def e131 : Slice := ⟨edges107,2147482623,[24],[5],[5]⟩
theorem cert131 : valid e131 true false false := by decide +kernel
theorem model131 : choose true false false = Family.finite := rfl
def e132 : Slice := ⟨edges107,2147482623,[25],[1],[1]⟩
theorem cert132 : valid e132 true false false := by decide +kernel
theorem model132 : choose true false false = Family.finite := rfl
def e133 : Slice := ⟨edges107,2147482623,[26],[5],[5]⟩
theorem cert133 : valid e133 true false false := by decide +kernel
theorem model133 : choose true false false = Family.finite := rfl
def e134 : Slice := ⟨edges107,2147482623,[27],[9],[9]⟩
theorem cert134 : valid e134 true false false := by decide +kernel
theorem model134 : choose true false false = Family.finite := rfl
def e135 : Slice := ⟨edges107,2147482623,[28],[28],[28]⟩
theorem cert135 : valid e135 false false false := by decide +kernel
theorem model135 : choose false false false = Family.finite := rfl
def e136 : Slice := ⟨edges107,2147482623,[29],[5],[5]⟩
theorem cert136 : valid e136 true false false := by decide +kernel
theorem model136 : choose true false false = Family.finite := rfl
def e137 : Slice := ⟨edges107,2147482623,[30],[1],[1]⟩
theorem cert137 : valid e137 true false false := by decide +kernel
theorem model137 : choose true false false = Family.finite := rfl
def edges138 : List Nat := [0, 4199810, 0, 2097152, 0, 4199810, 2147745792, 4199810, 8193, 4630562884, 32, 4630562884, 0, 0, 4630562884, 2097152, 4664117316, 1234240024, 4630562884, 0, 524288, 0, 0, 4199810, 4630562884, 4630562884, 4630562884, 4630562884, 4630562884, 0, 4664117316, 4630562884, 4630562884]
def e138 : Slice := ⟨edges138,8589933567,[0],[8],[8]⟩
theorem cert138 : valid e138 true false false := by decide +kernel
theorem model138 : choose true false false = Family.finite := rfl
def e139 : Slice := ⟨edges138,8589933567,[1],[1],[1]⟩
theorem cert139 : valid e139 true true false := by decide +kernel
theorem model139 : choose true true false = Family.counter := rfl
def e140 : Slice := ⟨edges138,8589933567,[1],[1, 1, 7],[1, 7, 1]⟩
theorem cert140 : valid e140 true true true := by decide +kernel
theorem model140 : choose true true true = Family.stack := rfl
def e141 : Slice := ⟨edges138,8589933567,[2],[9],[9]⟩
theorem cert141 : valid e141 true false false := by decide +kernel
theorem model141 : choose true false false = Family.finite := rfl
def e142 : Slice := ⟨edges138,8589933567,[3],[17],[17]⟩
theorem cert142 : valid e142 true false false := by decide +kernel
theorem model142 : choose true false false = Family.finite := rfl
def e143 : Slice := ⟨edges138,8589933567,[4],[17],[17]⟩
theorem cert143 : valid e143 true false false := by decide +kernel
theorem model143 : choose true false false = Family.finite := rfl
def e144 : Slice := ⟨edges138,8589933567,[5],[5, 1, 10],[5, 1, 10]⟩
theorem cert144 : valid e144 true true false := by decide +kernel
theorem model144 : choose true true false = Family.counter := rfl
def e145 : Slice := ⟨edges138,8589933567,[5],[5, 1, 10, 5, 7, 10],[5, 7, 10, 5, 1, 10]⟩
theorem cert145 : valid e145 true true true := by decide +kernel
theorem model145 : choose true true true = Family.stack := rfl
def e146 : Slice := ⟨edges138,8589933567,[6],[6, 18],[6, 18]⟩
theorem cert146 : valid e146 true true false := by decide +kernel
theorem model146 : choose true true false = Family.counter := rfl
def e147 : Slice := ⟨edges138,8589933567,[6],[6, 18, 6, 31],[6, 31, 6, 18]⟩
theorem cert147 : valid e147 true true true := by decide +kernel
theorem model147 : choose true true true = Family.stack := rfl
def e148 : Slice := ⟨edges138,8589933567,[7],[7, 1],[7, 1]⟩
theorem cert148 : valid e148 true true false := by decide +kernel
theorem model148 : choose true true false = Family.counter := rfl
def e149 : Slice := ⟨edges138,8589933567,[7],[7, 1, 7],[7, 7, 1]⟩
theorem cert149 : valid e149 true true true := by decide +kernel
theorem model149 : choose true true true = Family.stack := rfl
def e150 : Slice := ⟨edges138,8589933567,[8],[5],[5]⟩
theorem cert150 : valid e150 true false false := by decide +kernel
theorem model150 : choose true false false = Family.finite := rfl
def e151 : Slice := ⟨edges138,8589933567,[9],[17],[17]⟩
theorem cert151 : valid e151 true false false := by decide +kernel
theorem model151 : choose true false false = Family.finite := rfl
def e152 : Slice := ⟨edges138,8589933567,[10, 5],[10, 5],[10, 5]⟩
theorem cert152 : valid e152 true true false := by decide +kernel
theorem model152 : choose true true false = Family.counter := rfl
def e153 : Slice := ⟨edges138,8589933567,[11],[11, 6, 18],[11, 6, 18]⟩
theorem cert153 : valid e153 true true false := by decide +kernel
theorem model153 : choose true true false = Family.counter := rfl
def e154 : Slice := ⟨edges138,8589933567,[11],[11, 6, 18, 11],[11, 11, 6, 18]⟩
theorem cert154 : valid e154 true true true := by decide +kernel
theorem model154 : choose true true true = Family.stack := rfl
def e155 : Slice := ⟨edges138,8589933567,[12],[5],[5]⟩
theorem cert155 : valid e155 true false false := by decide +kernel
theorem model155 : choose true false false = Family.finite := rfl
def e156 : Slice := ⟨edges138,8589933567,[13],[8],[8]⟩
theorem cert156 : valid e156 true false false := by decide +kernel
theorem model156 : choose true false false = Family.finite := rfl
def e157 : Slice := ⟨edges138,8589933567,[14],[14, 6, 18],[14, 6, 18]⟩
theorem cert157 : valid e157 true true false := by decide +kernel
theorem model157 : choose true true false = Family.counter := rfl
def e158 : Slice := ⟨edges138,8589933567,[14],[14, 6, 18, 14, 11],[14, 11, 14, 6, 18]⟩
theorem cert158 : valid e158 true true true := by decide +kernel
theorem model158 : choose true true true = Family.stack := rfl
def e159 : Slice := ⟨edges138,8589933567,[15],[9],[9]⟩
theorem cert159 : valid e159 true false false := by decide +kernel
theorem model159 : choose true false false = Family.finite := rfl
def e160 : Slice := ⟨edges138,8589933567,[16],[17],[17]⟩
theorem cert160 : valid e160 true false false := by decide +kernel
theorem model160 : choose true false false = Family.finite := rfl
def e161 : Slice := ⟨edges138,8589933567,[17],[17],[17]⟩
theorem cert161 : valid e161 false false false := by decide +kernel
theorem model161 : choose false false false = Family.finite := rfl
def e162 : Slice := ⟨edges138,8589933567,[18],[18, 6],[18, 6]⟩
theorem cert162 : valid e162 true true false := by decide +kernel
theorem model162 : choose true true false = Family.counter := rfl
def e163 : Slice := ⟨edges138,8589933567,[18],[18, 6, 18, 11, 6],[18, 11, 6, 18, 6]⟩
theorem cert163 : valid e163 true true true := by decide +kernel
theorem model163 : choose true true true = Family.stack := rfl
def e164 : Slice := ⟨edges138,8589933567,[19],[20],[20]⟩
theorem cert164 : valid e164 true false false := by decide +kernel
theorem model164 : choose true false false = Family.finite := rfl
def e165 : Slice := ⟨edges138,8589933567,[20],[17],[17]⟩
theorem cert165 : valid e165 true false false := by decide +kernel
theorem model165 : choose true false false = Family.finite := rfl
def e166 : Slice := ⟨edges138,8589933567,[21],[3],[3]⟩
theorem cert166 : valid e166 true false false := by decide +kernel
theorem model166 : choose true false false = Family.finite := rfl
def e167 : Slice := ⟨edges138,8589933567,[22],[5],[5]⟩
theorem cert167 : valid e167 true false false := by decide +kernel
theorem model167 : choose true false false = Family.finite := rfl
def e168 : Slice := ⟨edges138,8589933567,[23],[17],[17]⟩
theorem cert168 : valid e168 true false false := by decide +kernel
theorem model168 : choose true false false = Family.finite := rfl
def e169 : Slice := ⟨edges138,8589933567,[24],[17],[17]⟩
theorem cert169 : valid e169 true false false := by decide +kernel
theorem model169 : choose true false false = Family.finite := rfl
def e170 : Slice := ⟨edges138,8589933567,[25],[16],[16]⟩
theorem cert170 : valid e170 true false false := by decide +kernel
theorem model170 : choose true false false = Family.finite := rfl
def e171 : Slice := ⟨edges138,8589933567,[26],[26, 6, 18],[26, 6, 18]⟩
theorem cert171 : valid e171 true true false := by decide +kernel
theorem model171 : choose true true false = Family.counter := rfl
def e172 : Slice := ⟨edges138,8589933567,[26],[26, 6, 18, 26, 11],[26, 11, 26, 6, 18]⟩
theorem cert172 : valid e172 true true true := by decide +kernel
theorem model172 : choose true true true = Family.stack := rfl
def e173 : Slice := ⟨edges138,8589933567,[27],[17],[17]⟩
theorem cert173 : valid e173 true false false := by decide +kernel
theorem model173 : choose true false false = Family.finite := rfl
def e174 : Slice := ⟨edges138,8589933567,[28],[28, 6, 18],[28, 6, 18]⟩
theorem cert174 : valid e174 true true false := by decide +kernel
theorem model174 : choose true true false = Family.counter := rfl
def e175 : Slice := ⟨edges138,8589933567,[28],[28, 6, 18, 28, 11],[28, 11, 28, 6, 18]⟩
theorem cert175 : valid e175 true true true := by decide +kernel
theorem model175 : choose true true true = Family.stack := rfl
def e176 : Slice := ⟨edges138,8589933567,[29],[29],[29]⟩
theorem cert176 : valid e176 false false false := by decide +kernel
theorem model176 : choose false false false = Family.finite := rfl
def e177 : Slice := ⟨edges138,8589933567,[30],[17],[17]⟩
theorem cert177 : valid e177 true false false := by decide +kernel
theorem model177 : choose true false false = Family.finite := rfl
def e178 : Slice := ⟨edges138,8589933567,[31],[31, 6],[31, 6]⟩
theorem cert178 : valid e178 true true false := by decide +kernel
theorem model178 : choose true true false = Family.counter := rfl
def e179 : Slice := ⟨edges138,8589933567,[31],[31, 6, 31, 11, 6],[31, 11, 6, 31, 6]⟩
theorem cert179 : valid e179 true true true := by decide +kernel
theorem model179 : choose true true true = Family.stack := rfl
def e180 : Slice := ⟨edges138,8589933567,[32],[32, 6, 18],[32, 6, 18]⟩
theorem cert180 : valid e180 true true false := by decide +kernel
theorem model180 : choose true true false = Family.counter := rfl
def e181 : Slice := ⟨edges138,8589933567,[32],[32, 6, 18, 32, 11],[32, 11, 32, 6, 18]⟩
theorem cert181 : valid e181 true true true := by decide +kernel
theorem model181 : choose true true true = Family.stack := rfl
def edges182 : List Nat := [0, 0, 600112, 293, 3560612, 0, 3561092, 0, 0, 3560580, 3560580, 0, 64, 0, 0, 0, 3568804, 32768, 0, 2, 3560580, 0]
def e182 : Slice := ⟨edges182,4193791,[0],[3],[3]⟩
theorem cert182 : valid e182 true false false := by decide +kernel
theorem model182 : choose true false false = Family.finite := rfl
def e183 : Slice := ⟨edges182,4193791,[1],[19],[19]⟩
theorem cert183 : valid e183 true false false := by decide +kernel
theorem model183 : choose true false false = Family.finite := rfl
def e184 : Slice := ⟨edges182,4193791,[2],[2, 4],[2, 4]⟩
theorem cert184 : valid e184 true true false := by decide +kernel
theorem model184 : choose true true false = Family.counter := rfl
def e185 : Slice := ⟨edges182,4193791,[2],[2, 4, 2, 16],[2, 16, 2, 4]⟩
theorem cert185 : valid e185 true true true := by decide +kernel
theorem model185 : choose true true true = Family.stack := rfl
def e186 : Slice := ⟨edges182,4193791,[3],[3],[3]⟩
theorem cert186 : valid e186 false false false := by decide +kernel
theorem model186 : choose false false false = Family.finite := rfl
def e187 : Slice := ⟨edges182,4193791,[4],[4, 2],[4, 2]⟩
theorem cert187 : valid e187 true true false := by decide +kernel
theorem model187 : choose true true false = Family.counter := rfl
def e188 : Slice := ⟨edges182,4193791,[4],[4, 2, 4, 10, 2],[4, 10, 2, 4, 2]⟩
theorem cert188 : valid e188 true true true := by decide +kernel
theorem model188 : choose true true true = Family.stack := rfl
def e189 : Slice := ⟨edges182,4193791,[5],[2],[2]⟩
theorem cert189 : valid e189 true false false := by decide +kernel
theorem model189 : choose true false false = Family.finite := rfl
def e190 : Slice := ⟨edges182,4193791,[6],[6, 2, 4, 12],[6, 2, 4, 12]⟩
theorem cert190 : valid e190 true true false := by decide +kernel
theorem model190 : choose true true false = Family.counter := rfl
def e191 : Slice := ⟨edges182,4193791,[6],[6, 2, 4, 12, 6, 9, 12],[6, 9, 12, 6, 2, 4, 12]⟩
theorem cert191 : valid e191 true true true := by decide +kernel
theorem model191 : choose true true true = Family.stack := rfl
def e192 : Slice := ⟨edges182,4193791,[7],[4],[4]⟩
theorem cert192 : valid e192 true false false := by decide +kernel
theorem model192 : choose true false false = Family.finite := rfl
def e193 : Slice := ⟨edges182,4193791,[8],[3],[3]⟩
theorem cert193 : valid e193 true false false := by decide +kernel
theorem model193 : choose true false false = Family.finite := rfl
def e194 : Slice := ⟨edges182,4193791,[9, 2],[9, 2, 4, 12, 6],[9, 2, 4, 12, 6]⟩
theorem cert194 : valid e194 true true false := by decide +kernel
theorem model194 : choose true true false = Family.counter := rfl
def e195 : Slice := ⟨edges182,4193791,[9, 2],[9, 2, 4, 12, 6, 9, 10, 12, 6],[9, 10, 12, 6, 9, 2, 4, 12, 6]⟩
theorem cert195 : valid e195 true true true := by decide +kernel
theorem model195 : choose true true true = Family.stack := rfl
def e196 : Slice := ⟨edges182,4193791,[10],[10, 2, 4],[10, 2, 4]⟩
theorem cert196 : valid e196 true true false := by decide +kernel
theorem model196 : choose true true false = Family.counter := rfl
def e197 : Slice := ⟨edges182,4193791,[10],[10, 2, 4, 10],[10, 10, 2, 4]⟩
theorem cert197 : valid e197 true true true := by decide +kernel
theorem model197 : choose true true true = Family.stack := rfl
def e198 : Slice := ⟨edges182,4193791,[11],[2],[2]⟩
theorem cert198 : valid e198 true false false := by decide +kernel
theorem model198 : choose true false false = Family.finite := rfl
def e199 : Slice := ⟨edges182,4193791,[12],[12, 6],[12, 6]⟩
theorem cert199 : valid e199 true true false := by decide +kernel
theorem model199 : choose true true false = Family.counter := rfl
def e200 : Slice := ⟨edges182,4193791,[13],[2],[2]⟩
theorem cert200 : valid e200 true false false := by decide +kernel
theorem model200 : choose true false false = Family.finite := rfl
def e201 : Slice := ⟨edges182,4193791,[14],[4],[4]⟩
theorem cert201 : valid e201 true false false := by decide +kernel
theorem model201 : choose true false false = Family.finite := rfl
def e202 : Slice := ⟨edges182,4193791,[15],[17],[17]⟩
theorem cert202 : valid e202 true false false := by decide +kernel
theorem model202 : choose true false false = Family.finite := rfl
def e203 : Slice := ⟨edges182,4193791,[16],[16, 2],[16, 2]⟩
theorem cert203 : valid e203 true true false := by decide +kernel
theorem model203 : choose true true false = Family.counter := rfl
def e204 : Slice := ⟨edges182,4193791,[16],[16, 2, 16, 10, 2],[16, 10, 2, 16, 2]⟩
theorem cert204 : valid e204 true true true := by decide +kernel
theorem model204 : choose true true true = Family.stack := rfl
def e205 : Slice := ⟨edges182,4193791,[17],[4],[4]⟩
theorem cert205 : valid e205 true false false := by decide +kernel
theorem model205 : choose true false false = Family.finite := rfl
def e206 : Slice := ⟨edges182,4193791,[18],[4],[4]⟩
theorem cert206 : valid e206 true false false := by decide +kernel
theorem model206 : choose true false false = Family.finite := rfl
def e207 : Slice := ⟨edges182,4193791,[19],[2],[2]⟩
theorem cert207 : valid e207 true false false := by decide +kernel
theorem model207 : choose true false false = Family.finite := rfl
def e208 : Slice := ⟨edges182,4193791,[20],[20, 2, 4],[20, 2, 4]⟩
theorem cert208 : valid e208 true true false := by decide +kernel
theorem model208 : choose true true false = Family.counter := rfl
def e209 : Slice := ⟨edges182,4193791,[20],[20, 2, 4, 20, 10],[20, 10, 20, 2, 4]⟩
theorem cert209 : valid e209 true true true := by decide +kernel
theorem model209 : choose true true true = Family.stack := rfl
def e210 : Slice := ⟨edges182,4193791,[21],[4],[4]⟩
theorem cert210 : valid e210 true false false := by decide +kernel
theorem model210 : choose true false false = Family.finite := rfl
#print axioms cert210
