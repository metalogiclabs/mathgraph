import Replay
open Synth
set_option maxRecDepth 8000
set_option maxHeartbeats 12000000
def pathG : Graph := [[(some 1),(some 1),(some 0),none],[(some 1),(some 1),none,none]]
def path0T : Table := [([0],[(some ([0],1)),(some ([1],1)),(some ([2],0)),none]),([0],[(some ([0],1)),(some ([1],1)),none,none])]
def path0S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem path0Ok : check pathG path0T [0] [[0, 0],[1, 0],[2, 0],[3, 0]] path0S 4 = true := by decide +kernel
#print axioms path0Ok
def path1T : Table := [([1],[(some ([0],1)),(some ([1],1)),(some ([2],0)),none]),([1],[(some ([0],1)),(some ([1],1)),none,none])]
def path1S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem path1Ok : check pathG path1T [1] [[0, 1],[1, 1],[2, 1],[3, 1]] path1S 4 = true := by decide +kernel
#print axioms path1Ok
def path2T : Table := [([2],[(some ([],1)),(some ([],2)),(some ([2],0)),none]),([],[(some ([0],1)),(some ([0],2)),none,none]),([],[(some ([1],1)),(some ([1],2)),none,none])]
def path2S : List Node := [⟨0,0,0,[]⟩,⟨1,1,0,[0]⟩,⟨1,2,0,[1]⟩,⟨1,1,1,[0]⟩,⟨1,2,1,[1]⟩]
theorem path2Ok : check pathG path2T [2] [[],[],[2, 2],[]] path2S 4 = true := by decide +kernel
#print axioms path2Ok
def path3T : Table := [([],[(some ([0],1)),(some ([1],1)),(some ([2],0)),none]),([],[(some ([0],1)),(some ([1],1)),none,none])]
def path3S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem path3Ok : check pathG path3T [] [[0],[1],[2],[3]] path3S 4 = true := by decide +kernel
#print axioms path3Ok
def textG : Graph := [[(some 1),(some 0),(some 0),(some 0),(some 0),(some 1)],[(some 1),none,(some 0),(some 0),(some 0),(some 1)]]
def text0T : Table := [([0],[(some ([0],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))]),([0],[(some ([0],1)),none,(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))])]
def text0S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem text0Ok : check textG text0T [0] [[0, 0],[1, 0],[2, 0],[3, 0],[4, 0],[5, 0]] text0S 6 = true := by decide +kernel
#print axioms text0Ok
def text1T : Table := [([1],[(some ([],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([],2))]),([2],[(some ([0],1)),none,(some ([0, 2],0)),(some ([0, 3],0)),(some ([0, 4],0)),(some ([0],2))]),([4],[(some ([5],1)),none,(some ([5, 2],0)),(some ([5, 3],0)),(some ([5, 4],0)),(some ([5],2))])]
def text1S : List Node := [⟨0,0,0,[]⟩,⟨1,1,0,[0]⟩,⟨1,2,0,[5]⟩,⟨1,1,1,[0]⟩,⟨1,2,1,[5]⟩]
theorem text1Ok : check textG text1T [1] [[2],[1, 1],[2, 1],[3, 1],[4, 1],[4]] text1S 6 = true := by decide +kernel
#print axioms text1Ok
def text2T : Table := [([2],[(some ([0],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))]),([2],[(some ([0],1)),none,(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))])]
def text2S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem text2Ok : check textG text2T [2] [[0, 2],[1, 2],[2, 2],[3, 2],[4, 2],[5, 2]] text2S 6 = true := by decide +kernel
#print axioms text2Ok
def text3T : Table := [([3],[(some ([0],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))]),([3],[(some ([0],1)),none,(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))])]
def text3S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem text3Ok : check textG text3T [3] [[0, 3],[1, 3],[2, 3],[3, 3],[4, 3],[5, 3]] text3S 6 = true := by decide +kernel
#print axioms text3Ok
def text4T : Table := [([4],[(some ([0],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))]),([4],[(some ([0],1)),none,(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))])]
def text4S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem text4Ok : check textG text4T [4] [[0, 4],[1, 4],[2, 4],[3, 4],[4, 4],[5, 4]] text4S 6 = true := by decide +kernel
#print axioms text4Ok
def text5T : Table := [([5],[(some ([0],1)),(some ([1],0)),(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))]),([5],[(some ([0],1)),none,(some ([2],0)),(some ([3],0)),(some ([4],0)),(some ([5],1))])]
def text5S : List Node := [⟨0,0,0,[]⟩,⟨1,1,1,[]⟩]
theorem text5Ok : check textG text5T [5] [[0, 5],[1, 5],[2, 5],[3, 5],[4, 5],[5, 5]] text5S 6 = true := by decide +kernel
#print axioms text5Ok
