function trajectory(version,seed,scene,folder)
% Call the original EKF functions without the interactive GUI.
global XX PX
configfile
warning('off','Octave:possible-matlab-short-circuit-operator')
assert(SWITCH_BATCH_UPDATE==1 && SWITCH_INFLATE_NOISE==0)
assert(GATE_REJECT==4 && GATE_AUGMENT==25)
assert(norm(R-diag([.01 (pi/180)^2]))<1e-14)
rng(seed,'twister')
x=zeros(3,1); P=zeros(3); truth=x;
if version==2, XX=x; PX=P; end
% Circle of radius about ten metres. A partial second lap revisits the map.
if scene==1
    lm=[32*rand(1,12)-16; 32*rand(1,12)-6];
else
    a=2*pi*(0:7)/8 + .1*rand();
    center=[13*cos(a); 10+13*sin(a)];
    offset=.36*[cos(3*a); sin(3*a)];
    lm=[center, center+offset];
end
features=1:columns(lm);
tags=[];
inputs=fopen(fullfile(folder,'inputs'),'w');
labels=fopen(fullfile(folder,'labels'),'w');
dlmwrite(fullfile(folder,'world'),lm','precision',17);
for t=1:1040
    steering=.38+.025*sin(.009*t+scene);
    truth=vehicle_model(truth,V,steering,WHEELBASE,DT_CONTROLS);
    [speed,turn]=add_control_noise(V,steering,Q,1);
    if version==1
        [x,P]=predict(x,P,speed,turn,Q,WHEELBASE,DT_CONTROLS);
    else
        predict(speed,turn,Q,WHEELBASE,DT_CONTROLS);
        x=XX; P=PX;
    end
    if mod(t,8)~=0, continue, end
    [z,seen]=get_observations(truth,lm,features,MAX_RANGE);
    z=add_observation_noise(z,R,1);
    if isempty(z), continue, end
    assert(numel(x)==3+2*numel(tags))
    fprintf(inputs,'%d %d\n',numel(x),columns(z));
    fprintf(inputs,'%.17g ',[x; P(:); z(:)]);
    fprintf(inputs,'\n');
    [zf,ids,zn]=data_associate(x,P,z,R,GATE_REJECT,GATE_AUGMENT);
    fi=1; ni=1; born=[];
    for k=1:columns(z)
        d=0; origin=0;
        if fi<=columns(zf) && isequal(zf(:,fi),z(:,k))
            d=ids(fi); fi=fi+1; origin=tags(d);
        elseif ni<=columns(zn) && isequal(zn(:,ni),z(:,k))
            d=-1; ni=ni+1; born(end+1)=seen(k);
        end
        fprintf(labels,'%d %d %d %d\n',d,seen(k),origin,any(tags==seen(k)));
    end
    assert(fi==columns(zf)+1 && ni==columns(zn)+1)
    tags=[tags born];
    if version==1
        if ~isempty(zf), [x,P]=update(x,P,zf,R,ids,1); end
        [x,P]=augment(x,P,zn,R);
    else
        if ~isempty(zf), update(zf,R,ids,1); end
        augment(zn,R);
    end
end
fclose(inputs); fclose(labels);
end
