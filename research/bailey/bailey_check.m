function bailey_check(version)
assert(ismember(version,[1 2]))
global XX PX
configfile
assert(GATE_REJECT==4 && GATE_AUGMENT==25)
x=[0;0;0;5;0];
P=diag([.005 .005 .0001 .005 .005]);
% Columns: range residual, R multiplier, match=1 / drop=0 / add=2
cases=[.4 1 0; .4 8 1; .4 2 0; .95 1 2; .95 8 0; .95 2 2];
for row=cases'
    gate(x,P,[5+row(1);0],row(2)*R,GATE_REJECT,GATE_AUGMENT,row(3))
end
for row=[.03 1; .07 0; .089 2]'
    C=P;
    C([1 4],[1 4])=[.09 row(1);row(1) .09];
    chol(C);
    gate(x,C,[5.65;0],R,GATE_REJECT,GATE_AUGMENT,row(2))
end
disp('Association checks passed')
z=[5.2;0];
H=[-1 0 0 1 0; 0 -.2 -1 0 .2];
K=P*H'/(H*P*H'+R);
A=eye(5)-K*H;
pref=A*P*A'+K*R*K';
for batch=[1 0]
    if version==1
        [y,B]=update(x,P,z,R,1,batch);
    else
        XX=x; PX=P;
        update(z,R,1,batch);
        y=XX; B=PX;
    end
    assert(norm(y-[-.05;0;0;5.05;0],inf)<1e-12)
    assert(norm(B-pref,'fro')<1e-12)
    fprintf('Passed batch=%d\n',batch)
end
end

function gate(x,P,z,R,a,b,w)
[f,i,n]=data_associate(x,P,z,R,a,b);
assert(all([size(f,2),numel(i),size(n,2)]==[w==1,w==1,w==2]))
if w==1, assert(isequal(i,1) && isequal(f,z)), end
if w==2, assert(isequal(n,z)), end
end
