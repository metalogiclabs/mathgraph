function check_gate(file)
warning('off','Octave:possible-matlab-short-circuit-operator')
configfile
f=fopen(file,'r');
count=0; conflicts=0; mismatch=0;
while true
    meta=fscanf(f,'%d',3);
    if isempty(meta), break, end
    n=meta(1); k=meta(2);
    x=fscanf(f,'%f',n); P=fscanf(f,'%f',[n n]);
    z=fscanf(f,'%f',[2 k]); want=fscanf(f,'%d',k);
    assert(numel(want)==k)
    [zf,ids,zn]=data_associate(x,P,z,R,GATE_REJECT,GATE_AUGMENT);
    fi=1; ni=1; got=zeros(k,1);
    for j=1:k
        if fi<=columns(zf) && isequal(zf(:,fi),z(:,j))
            got(j)=ids(fi); fi=fi+1;
        elseif ni<=columns(zn) && isequal(zn(:,ni),z(:,j))
            got(j)=-1; ni=ni+1;
        end
    end
    assert(fi==columns(zf)+1 && ni==columns(zn)+1)
    mismatch=mismatch+sum(got~=want);
    count=count+k;
    conflicts=conflicts+numel(ids)-numel(unique(ids));
end
fclose(f);
fprintf('NATIVE observations %d lower_bound %d differences %d\n',count,conflicts,mismatch)
assert(count>0 && mismatch==0)
end
