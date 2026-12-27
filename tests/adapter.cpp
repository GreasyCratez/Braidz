// Desktop test adapter. Compile against the same SDK host implementation as host_sim.
#define main sdk_host_cli_main
#include "host_sim.cpp"
#undef main
#include <chrono>
#include <fstream>

int main(int argc, char** argv)
{
    if (argc < 8) return 2;
    Plug plugin;
    plugin.path = argv[1];
    int rate = std::stoi(argv[2]), block = std::stoi(argv[3]), program = std::stoi(argv[4]);
    int frames = std::stoi(argv[5]);
    if (rate < 8000 || block < 1 || block > 4096 || frames < 1) return 2;
    std::ifstream input(argv[6], std::ios::binary);
    std::ofstream output(argv[7], std::ios::binary);
    Report report;
    report.print = false;
    if (!input || !output || !mpcLoad(plugin, report, rate, block)) return 1;
    AEffect* e = plugin.e;
    if (e->numInputs != 2 || e->numOutputs != 2 || !e->processReplacing ||
        program < -1 || program >= e->numPrograms) return 2;
    mpcPrepare(plugin, rate, block);
    if(argc==8 && frames==1){
        auto recipe=[&](int j){return int(e->getParameter(e,6+4*j)*3+.5f);};
        for(int mask=0;mask<8;mask++)for(int code=0;code<64;code++){
            for(int j=0;j<3;j++){
                e->setParameter(e,6+4*j,((code>>(2*j))&3)/3.f);
                e->setParameter(e,7+4*j,(mask>>j)&1);
            }
            e->setParameter(e,2,1);
            if(e->getParameter(e,2)!=0)return 10;
            int after[3];
            for(int j=0;j<3;j++){
                after[j]=recipe(j);
                if((after[j]==((code>>(2*j))&3))!=bool(mask&(1<<j)))return 11;
            }
            void* data=nullptr;
            auto len=disp(e,effGetChunk,0,0,&data);
            if(len<1)return 12;
            std::vector<char> chunk((char*)data,(char*)data+len);
            disp(e,effSetProgram,0,1);
            if(!disp(e,effSetChunk,0,len,chunk.data()))return 13;
            for(int j=0;j<3;j++)if(recipe(j)!=after[j])return 14;
            e->setParameter(e,16,1);
            if(e->getParameter(e,16)!=0)return 15;
            for(int j=0;j<3;j++)if(recipe(j)!=((code>>(2*j))&3))return 16;
        }
        mpcClose(plugin);
        return 0;
    }
    if (program >= 0) disp(e, effSetProgram, 0, program);
    for(int j=8;j+1<argc;j+=2)e->setParameter(e,std::stoi(argv[j]),std::stof(argv[j+1]));
    std::vector<float> samples(2 * block), left(block), right(block), outL(block), outR(block);
    float* in[] = {left.data(), right.data()};
    float* out[] = {outL.data(), outR.data()};
    double worst = 0;
    for (int frame = 0; frame < frames; frame += block) {
        int n = std::min(block, frames - frame);
        if (!input.read(reinterpret_cast<char*>(samples.data()), n * 2 * sizeof(float))) return 1;
        for (int i = 0; i < n; ++i) { left[i] = samples[2*i]; right[i] = samples[2*i+1]; }
        auto start = std::chrono::steady_clock::now();
        e->processReplacing(e, in, out, n);
        double elapsed = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now()-start).count();
        worst = std::max(worst, elapsed);
        for (int i = 0; i < n; ++i) { samples[2*i] = outL[i]; samples[2*i+1] = outR[i]; }
        output.write(reinterpret_cast<const char*>(samples.data()), n * 2 * sizeof(float));
        g.samplePos += n;
    }
    mpcClose(plugin);
    output.flush();
    std::printf("%.3f\n", worst);
    return output && !report.fails ? 0 : 1;
}

