function paired(seed)
% Both EKF v2 instances receive identical controls and observations.
% The second instance drops a match only on incompatible beacon ranges.
global XX PX
configfile
warning('off','Octave:possible-matlab-short-circuit-operator')
anchors=[-18 20; -9 -6]; err=.025;
rng(seed+29033,'twister')
noise=err*(2*rand(2,16,130)-1);
rng(seed,'twister')
a=2*pi*(0:7)/8+.1*rand();
center=[13*cos(a);10+13*sin(a)];
lm=[center, center+.36*[cos(3*a);sin(3*a)]];
truth=zeros(3,1);
initial=struct('x',truth,'P',zeros(3),'stored',zeros(2,0),'id',[], ...
    'wrong',0,'ok',0,'veto',0,'false_alarm',0,'sse',0,'dup',0);
state=[initial initial];
for t=1:1040
    steering=.38+.025*sin(.009*t+2);
    truth=vehicle_model(truth,V,steering,WHEELBASE,DT_CONTROLS);
    [speed,turn]=add_control_noise(V,steering,Q,1);
    if mod(t,8)==0
        [z,seen]=get_observations(truth,lm,1:columns(lm),MAX_RANGE);
        z=add_observation_noise(z,R,1);
        now=zeros(2,numel(seen));
        for b=1:2
            now(b,:)=sqrt(sum((lm(:,seen)-anchors(:,b)).^2,1));
        end
        now=now+noise(:,1:numel(seen),t/8);
    end
    for arm=1:2
        st=state(arm);
        XX=st.x; PX=st.P;
        predict(speed,turn,Q,WHEELBASE,DT_CONTROLS);
        if mod(t,8)==0 && ~isempty(z)
            [zf,ids,zn]=data_associate(XX,PX,z,R,GATE_REJECT,GATE_AUGMENT);
            fi=[]; ni=[];
            if ~isempty(zf), [~,fi]=ismember(zf',z','rows'); end
            if ~isempty(zn), [~,ni]=ismember(zn',z','rows'); end
            fi=fi(:)'; ni=ni(:)';
            assert(all(fi>0) && all(ni>0))
            keep=true(1,numel(ids));
            if arm==2 && ~isempty(ids)
                keep=compatible(st.stored(:,ids),now(:,fi),err);
            end
            % Scoring alone sees feature IDs. No replacement match is guessed.
            bad=false(1,numel(ids));
            if ~isempty(ids), bad=seen(fi)~=st.id(ids); end
            st.wrong=st.wrong+sum(bad & keep);
            st.ok=st.ok+sum(~bad & keep);
            st.veto=st.veto+sum(~keep);
            st.false_alarm=st.false_alarm+sum(~keep & ~bad);
            st.dup=st.dup+sum(ismember(seen(ni),st.id));
            if any(keep), update(zf(:,keep),R,ids(keep),1); end
            augment(zn,R)
            st.stored=[st.stored now(:,ni)];
            if ~isempty(ni), st.id=[st.id seen(ni)]; end
        end
        st.sse=st.sse+sum((XX(1:2)-truth(1:2)).^2);
        st.x=XX; st.P=PX;
        state(arm)=st;
    end
end
for arm=1:2
    st=state(arm);
    assert(st.false_alarm==0 && isfinite(st.sse))
    fprintf('PAIR %d %d %d %d %d %d %d %d %.12g\n',seed,arm,st.wrong,st.ok, ...
        st.veto,st.false_alarm,st.dup,numel(st.id),sqrt(st.sse/1040));
end
end

function keep=compatible(previous,current,error_bound)
keep=all(abs(previous-current)<=2*error_bound+1e-8,1);
end
