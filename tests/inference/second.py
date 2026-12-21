from blind import words,xml,run,interpret
root=xml.Element('r')
oracle=xml.XPath('normalize-space($x)')
for alphabet,n in [(' a',12),(' aB\t',7)]:
    m=run({x:str(oracle(root,x=x)) for x in words(alphabet,0,5)})
    for x in words(alphabet,6,n):
        print(x+':'+interpret(m,x))
