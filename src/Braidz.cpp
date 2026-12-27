// Stereo input -> Body + Edge + Space -> wet blend -> level and ceiling -> smoothed bypass.
#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include <cmath>
#include <algorithm>
#include <vector>

namespace {
float clampf(float x,float lo=0,float hi=1){return std::max(lo,std::min(hi,x));}
float mix(float x,float y,float k){return x+(y-x)*k;}
float wrap(float x){return x-std::floor(x);}
float soft(float x){return x/std::sqrt(1+x*x);}
float safe(float x){
    return std::abs(x)<.8f?x:std::copysign(.8f+.17f*soft((std::abs(x)-.8f)/.17f),x);
}
float sine(float phase){
    float x=wrap(phase)*2-1;
    float y=-4*x*(1-std::abs(x));
    return y+.225f*(y*std::abs(y)-y);
}
// Schmitt crossings on a low-passed mono signal. Require consecutive stable periods.
struct Tracker {
    float low=0,low2=0,peak=0,last=0,hz=220,confidence=0;
    int age=0;
    bool armed=false;
    void tick(float x,float sr){
        float k=clampf(6500/sr);
        low+=k*(x-low); low2+=k*(low-low2);
        peak=std::max(std::abs(low2),peak*(1-20/sr));
        if(age<int(sr))++age;
        if(low2<-.25f*peak)armed=true;
        if(armed && low2>.25f*peak && peak>.0005f){
            float f=sr/std::max(1,age);
            if(f>40 && f<1600 && std::abs(last-f)<.12f*f){
                hz=f; confidence=1;
            }
            last=f;age=0;armed=false;
        }
        if(age>sr*.035f)confidence*=1-90/sr;
    }
};
}
class Braidz : public mpc::Plugin {
    static constexpr int N=41;
    float sr=44100,p[N]{},env=0;
    Tracker tracker;
    bool fresh=true;
    static mpc::PluginInfo infoForHost(){
        mpc::PluginInfo info;
        info.name="Braidz"; info.vendor="GreasyCratez";
        info.uniqueId=MPC_FOURCC('G','B','r','D');
        info.version=1000; info.isInstrument=false;
        info.numInputs=info.numOutputs=2; info.tailSamples=2646000;
        return info;
    }
public:
    Braidz():mpc::Plugin(infoForHost()){
        addParam(mpc::intParam("level", "Level", -12, 12, 0, "dB")); // 0
        addParam(mpc::intParam("mix", "Mix", 0, 100, 50, "%")); // 1
        addParam(mpc::boolParam("blend", "Blend", false)); // 2
        addParam(mpc::boolParam("active", "Active", true)); // 3
        addParam(mpc::intParam("a_gain", "Body", 0, 100, 72, "%")); // 4
        addParam(mpc::logParam("a_tone", "Body Tone", 100, 12000, 1800, "Hz", 0)); // 5
        addParam(mpc::choiceParam("a_recipe", "Body Recipe", {"Velvet", "Wire", "Reed", "Brass"}, 0)); // 6
        addParam(mpc::boolParam("a_lock", "Body Lock", false)); // 7
        addParam(mpc::intParam("b_gain", "Edge", 0, 100, 54, "%")); // 8
        addParam(mpc::logParam("b_tone", "Edge Tone", 100, 12000, 5200, "Hz", 0)); // 9
        addParam(mpc::choiceParam("b_recipe", "Edge Recipe", {"Halo", "Glass", "Flute", "Hollow"}, 1)); // 10
        addParam(mpc::boolParam("b_lock", "Edge Lock", false)); // 11
        addParam(mpc::intParam("c_gain", "Space", 0, 100, 40, "%")); // 12
        addParam(mpc::logParam("c_time", "Time", 40, 800, 320, "ms", 0)); // 13
        addParam(mpc::choiceParam("c_recipe", "Space Recipe", {"Mist", "Orbit", "Rain", "Dusk"}, 2)); // 14
        addParam(mpc::boolParam("c_lock", "Space Lock", false)); // 15
        addParam(mpc::boolParam("undo", "Undo", false)); // 16
        addParam(mpc::logParam("attack", "Attack", 1, 500, 8, "ms", 0)); // 17
        addParam(mpc::logParam("release", "Release", 20, 3000, 240, "ms", 0)); // 18
        addParam(mpc::intParam("gate", "Gate", -80, -20, -60, "dB")); // 19
        addParam(mpc::intParam("glide", "Glide", 0, 500, 40, "ms")); // 20
        addParam(mpc::intParam("a_drive", "Body Drive", 0, 100, 35, "%")); // 21
        addParam(mpc::logParam("a_cut", "Body Cut", 20, 500, 40, "Hz", 0)); // 22
        addParam(mpc::choiceParam("a_oct", "Body Oct", {"-1", "0", "+1"}, 1)); // 23
        addParam(mpc::choiceParam("a_mode", "Body Mode", {"Drive", "Pulse"}, 0)); // 24
        addParam(mpc::intParam("b_drive", "Edge Drive", 0, 100, 30, "%")); // 25
        addParam(mpc::intParam("b_res", "Edge Reso", 0, 100, 42, "%")); // 26
        addParam(mpc::choiceParam("b_oct", "Edge Oct", {"0", "+1", "+2"}, 1)); // 27
        addParam(mpc::choiceParam("b_mode", "Edge Mode", {"Rect", "Reso", "Saw"}, 0)); // 28
        addParam(mpc::intParam("c_send", "Send", 0, 100, 80, "%")); // 29
        addParam(mpc::intParam("c_feedback", "Feedback", 0, 90, 38, "%")); // 30
        addParam(mpc::intParam("c_damp", "Damp", 0, 100, 45, "%")); // 31
        addParam(mpc::choiceParam("c_route", "Route", {"Input", "A", "B", "A+B"}, 0)); // 32
        addParam(mpc::intParam("b_sag", "Sag", 0, 100, 0, "%")); // 33
        addParam(mpc::intParam("b_fray", "Fray", 0, 100, 0, "%")); // 34
        addParam(mpc::intParam("b_smear", "Smear", 0, 100, 0, "%")); // 35
        addParam(mpc::intParam("b_slip", "Slip", 0, 100, 0, "%")); // 36
        addParam(mpc::intParam("b_swap", "Swap", 0, 100, 0, "%")); // 37
        addParam(mpc::intParam("b_dust", "Dust", 0, 100, 0, "%")); // 38
        addParam(mpc::choiceParam("b_bus", "Bus", {"Clean", "Series", "Split"}, 0)); // 39
        addParam(mpc::boolParam("b_bend", "Bend", false)); // 40
        addProgram("Init", {0, 50, 0, 1, 72, 1800, 0, 0, 54, 5200, 1, 0, 40, 320, 2, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Soft Current", {0, 50, 0, 1, 72, 1800, 0, 0, 54, 5200, 1, 0, 40, 320, 2, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Wire Choir", {0, 62, 0, 1, 54, 1800, 1, 0, 40, 5200, 3, 0, 30, 235, 1, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 1, 80, 38, 45, 3, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Blue Hour", {0, 65, 0, 1, 72, 1800, 2, 0, 54, 5200, 2, 0, 40, 320, 3, 0, 0, 42, 240, -60, 40, 35, 40, 1, 1, 30, 42, 1, 2, 80, 58, 45, 3, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Empty Platform", {0, 50, 0, 1, 49, 1800, 3, 0, 37, 5200, 0, 0, 54, 465, 0, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 65, 45, 0, 0, 0, 50, 0, 40, 0, 0, 1});
        addProgram("Silk Stack", {0, 50, 0, 1, 72, 1400, 0, 0, 54, 4200, 0, 0, 40, 320, 0, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Glass Organ", {0, 50, 0, 1, 56, 1800, 1, 0, 53, 5200, 1, 0, 23, 320, 1, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Reed Meadow", {0, 50, 0, 1, 44, 1800, 2, 0, 33, 5200, 2, 0, 24, 320, 2, 0, 0, 25, 480, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Brass Parade", {0, 50, 0, 1, 16, 1800, 3, 0, 12, 5200, 3, 0, 5, 320, 3, 0, 0, 8, 240, -60, 40, 55, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Slow Bow", {0, 50, 0, 1, 43, 1800, 0, 0, 33, 5200, 2, 0, 33, 320, 0, 0, 0, 260, 1200, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 50, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Tight Pluck", {0, 50, 0, 1, 59, 1800, 1, 0, 44, 5200, 0, 0, 16, 140, 2, 0, 0, 1, 90, -45, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Low Engine", {0, 50, 0, 1, 38, 900, 0, 0, 14, 5200, 3, 0, 18, 320, 3, 0, 0, 8, 240, -60, 40, 35, 40, 0, 1, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("High Lantern", {0, 50, 0, 1, 61, 1800, 2, 0, 45, 8000, 1, 0, 38, 320, 1, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 2, 2, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Gliding Lead", {0, 50, 0, 1, 28, 1800, 1, 0, 21, 5200, 3, 0, 15, 380, 2, 0, 0, 8, 240, -60, 220, 35, 40, 1, 1, 30, 42, 1, 2, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Resonant Creek", {0, 50, 0, 1, 72, 1800, 2, 0, 66, 3200, 3, 0, 40, 320, 1, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 78, 1, 1, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Octave Ladder", {0, 50, 0, 1, 48, 1800, 3, 0, 37, 5200, 0, 0, 30, 320, 0, 0, 0, 8, 240, -60, 40, 35, 40, 0, 0, 30, 42, 2, 0, 80, 38, 45, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Far Orbit", {0, 50, 0, 1, 72, 1800, 0, 0, 54, 5200, 0, 0, 70, 540, 1, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 62, 45, 3, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Rain Window", {0, 50, 0, 1, 34, 1800, 1, 0, 25, 5200, 2, 0, 30, 260, 2, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 55, 30, 2, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Dusk Harbour", {0, 50, 0, 1, 32, 1800, 3, 0, 24, 5200, 2, 0, 30, 700, 3, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 58, 70, 0, 0, 0, 0, 0, 0, 0, 0, 0});
        addProgram("Bent: Torn Ribbon", {0, 50, 0, 1, 23, 1800, 1, 0, 17, 5200, 0, 0, 13, 320, 0, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 45, 65, 0, 0, 0, 0, 1, 1});
        addProgram("Bent: Loose Gears", {0, 50, 0, 1, 32, 1800, 3, 0, 24, 5200, 3, 0, 18, 320, 2, 0, 0, 8, 240, -60, 40, 35, 40, 1, 0, 30, 42, 1, 0, 80, 38, 45, 0, 0, 0, 35, 60, 40, 50, 2, 1});
    }
    // Push buttons run on parameter delivery. Never call the host from process().
    std::atomic<int> previous{-1};
    std::atomic_flag acting=ATOMIC_FLAG_INIT;
    unsigned seed=0x49e23576;
    void parameterChanged(int index,float value) override{
        if(index==6||index==10||index==14)previous.store(-1);
        if((index!=2 && index!=16)||value<.5f)return;
        set(index,0);
        if(acting.test_and_set())return;
        int old=getInt(6)+4*getInt(10)+16*getInt(14);
        int next=index==16?previous.exchange(-1):old;
        if(index==2){
            for(int j=0;j<3;j++){
                if(getBool(7+4*j))continue;
                seed=1664525u*seed+1013904223u;
                int before=(old>>(2*j))&3;
                int after=(before+1+int((seed>>8)%3))%4;
                next+=(after-before)*(1<<(2*j));
            }
        }
        if(next>=0 && next!=old){
            for(int j=0;j<3;j++)set(6+4*j,(next>>(2*j))&3);
            for(int j=0;j<3;j++)notifyHostParameterChanged(6+4*j);
            if(index==2)previous.store(old);
        }
        notifyHostParameterChanged(index);
        acting.clear();
    }
    void saveExtraState(std::vector<uint8_t>& out) override{out.push_back(uint8_t(previous.load()+1));}
    void loadExtraState(const uint8_t* data,size_t n) override{
        previous.store(n==1 && data[0]<=64?int(data[0])-1:-1);
    }
    struct Channel {
        float high=0,body=0,dc=0,edge=0,bp=0,lp=0,damp=0;
        std::vector<float> ring;
    } lane[2];
    int write=0,valid=0,size=0;
    float hz=220,phaseA=0,phaseB=0,lfo=0,confidence=0,weight[3][4]{};
    void prepare(double rate,int) override{
        sr=clampf(float(rate),8000,384000);
        size=int(sr*1.25f)+8;
        for(auto& ch:lane)ch.ring.assign(size,0);
        reset();
    }
    void reset() override{
        for(auto& ch:lane)ch.high=ch.body=ch.dc=ch.edge=ch.bp=ch.lp=ch.damp=0;
        write=valid=0;hz=220;env=phaseA=phaseB=lfo=confidence=0;tracker=Tracker{};fresh=true;
    }
    float tap(Channel& ch,float delay){
        delay=clampf(delay,2,float(size-3));
        int n=int(delay);
        if(n+1>valid)return 0;
        int a=write-n;if(a<0)a+=size;
        return mix(ch.ring[a],ch.ring[a?a-1:size-1],delay-n);
    }
    // Polynomial band-limited step at each oscillator discontinuity.
    static float blep(float t,float dt){
        if(t<dt){float u=t/dt-1;return -u*u;}
        if(t>1-dt){float u=(t-1)/dt+1;return u*u;}
        return 0;
    }
    void process(mpc::ProcessContext& ctx) override{
        float t[N];for(int i=0;i<N;i++)t[i]=get(i);
        t[0]=std::pow(10.f,t[0]*.05f);
        t[19]=std::pow(10.f,t[19]*.05f);
        if(!t[40])std::fill(t+33,t+40,0.f);
        if(fresh)std::copy(t,t+N,p);
        int bus=int(t[39]),route=int(t[32]);
        float multA=.5f*(1<<int(t[23])),multB=float(1<<int(t[27]));
        for(int i=0;i<ctx.numFrames;i++){
            float x[2]{},wet[2]{},echo[2]{};
            for(int c=0;c<2;c++){
                int j=ctx.numInputs==1?0:c;
                if(ctx.inputs && j<ctx.numInputs && ctx.inputs[j]){
                    float v=ctx.inputs[j][i];x[c]=std::isfinite(v)?clampf(v,-8,8):0;
                }
            }
            for(int k=0;k<N;k++)p[k]+=(t[k]-p[k])*(170/sr);
            for(int j=0;j<3;j++)for(int k=0;k<4;k++){
                float target=int(t[6+j*4])==k?1.f:0.f;
                float& w=weight[j][k];w=fresh?target:mix(w,target,150/sr);
            }
            const float *a=weight[0],*b=weight[1],*d=weight[2];
            float peak=std::max(std::abs(x[0]),std::abs(x[1]));
            env+=clampf(1000/(sr*(peak>env?p[17]:p[18])))*(peak-env);
            float gate=clampf((env-p[19])/(p[19]+.00001f));
            tracker.tick((x[0]+x[1])*.5f,sr);
            hz+=clampf(1000/(sr*(1+p[20]+p[36]*5)))*(tracker.hz-hz);
            confidence+=(tracker.confidence-confidence)*120/sr;
            float incA=clampf(hz*multA/sr,.00001f,.4f),incB=clampf(hz*multB/sr,.00001f,.4f);
            float duty=.5f-.15f*a[2]-.24f*p[33]*.01f;
            float pulse=(phaseA<duty?1.f:-1.f)+blep(phaseA,incA)-blep(wrap(phaseA-duty),incA)-(2*duty-1);
            float saw=2*phaseB-1-blep(phaseB,incB);
            phaseA=wrap(phaseA+incA);phaseB=wrap(phaseB+incB);
            lfo=wrap(lfo+(.17f+.39f*d[1])/sr);
            float amp=gate*confidence*env;
            float ka=p[5]*(.55f*a[0]+1.5f*a[1]+a[2]+2*a[3])*6.28f/sr;
            float kb=p[9]*(.6f*b[0]+1.3f*b[1]+.37f*b[2]+b[3])*6.28f/sr;
            float g=clampf(.5f*kb,.001f,1.8f),q=1.65f-.014f*p[26];
            float base=p[13]*sr*.001f;
            for(int c=0;c<2;c++){
                Channel& ch=lane[c];
                // Body: high pass, saturate or inject pulse, then roll off the top.
                ch.high+=clampf(6.28f*p[22]/sr)*(x[c]-ch.high);
                float v=(x[c]-ch.high)*gate;
                float drive=1+p[21]*(.018f+.05f*a[1]+.085f*a[3]);
                float body=soft(mix(v,pulse*amp,p[24])*drive)/(1+.25f*(drive-1));
                ch.body+=ka/(1+ka)*(body-ch.body);
                float A=ch.body;
                // Edge: rectification, stable state-variable band-pass, or tracked saw.
                float u=soft((bus==1?A:x[c])*gate*(1+.025f*p[25]));
                float shape=b[0]*std::abs(u)+b[1]*u*u*2+b[2]*u+b[3]*sine(.55f*u);
                shape=mix(shape,sine(shape*.9f),p[34]*.01f);
                ch.dc+=(shape-ch.dc)*125/sr;
                float band=(ch.bp+g*(u-ch.lp))/(1+g*(g+q));
                float low=ch.lp+g*band;
                ch.bp=2*band-ch.bp;ch.lp=2*low-ch.lp;
                float edge=mix(mix(shape-ch.dc,band,clampf(p[28])),saw*amp*(1+.012f*p[25]),clampf(p[28]-1));
                ch.edge+=kb/(1+kb)*(edge-ch.edge);
                float B=ch.edge;
                // Space: stationary donor taps crossfade without changing the write head.
                float wobble=(c?-1:1)*sine(lfo)*sr*.001f;
                float tail=d[0]*tap(ch,base*.42f+wobble)+d[1]*tap(ch,base*(c?.75f:1.f)+2*wobble)
                          +d[2]*tap(ch,base)+d[3]*tap(ch,base*1.19f+3*wobble);
                float smear=.005f*p[35]+.21f*d[2];
                tail=mix(tail,tap(ch,base*.613f-wobble),smear);
                float damp=clampf((1-.0094f*p[31])*(1-.65f*d[3])*48000/sr);
                ch.damp+=damp*(tail-ch.damp);
                echo[c]=mix(ch.damp,std::trunc(ch.damp*32)/32,p[38]*.01f);
                float send=route==0?x[c]:route==1?A:route==2?B:.65f*(A+B);
                ch.ring[write]=send*p[29]*.01f*gate*(1-d[3]*(1-clampf(env*6)));
                float direct=bus==2?(c?B*p[8]:A*p[4]):A*p[4]+B*p[8];
                wet[c]=.01f*(direct+echo[c]*p[12]);
            }
            for(int c=0;c<2;c++){
                lane[c].ring[write]=soft(lane[c].ring[write]+p[30]*.01f*mix(echo[c],echo[1-c],.01f*p[37]));
                float y=safe(p[0]*mix(x[c],wet[c],p[1]*.01f));
                if(ctx.outputs && c<ctx.numOutputs && ctx.outputs[c])ctx.outputs[c][i]=mix(x[c],y,p[3]);
            }
            if(++write>=size)write=0;
            valid=std::min(valid+1,size);
            fresh=false;
        }
    }
};
GC_PLUGIN_ENTRY(Braidz)
