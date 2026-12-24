// One instrument, one session, top-of-book snapshots. Prices in USD x 10,000.
#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

using i64 = std::int64_t;
struct Quote { i64 seq, ns, bid, bid_qty, ask, ask_qty; };
struct Features { i64 spread; double mid, imbalance, micro; };

Quote decode(std::string_view line) {
    std::array<i64,6> v{};
    for (std::size_t i=0; i<v.size(); ++i) {
        auto sep=line.find(',');
        if ((sep==line.npos)!=(i==v.size()-1)) throw std::runtime_error("expected six integers");
        auto field=line.substr(0,sep);
        auto end=field.data()+field.size();
        auto result=std::from_chars(field.data(),end,v[i]);
        if (result.ec!=std::errc{} || result.ptr!=end) throw std::runtime_error("bad integer");
        if (sep!=line.npos) line.remove_prefix(sep+1);
    }
    return {v[0],v[1],v[2],v[3],v[4],v[5]};
}

Features calculate(const Quote& q) {
    if (q.bid<=0 || q.ask<=q.bid || q.ask>=9999999999LL ||
        q.bid_qty<=0 || q.ask_qty<=0 || q.bid_qty>1000000000000LL || q.ask_qty>1000000000000LL)
        throw std::runtime_error("invalid, empty, locked or crossed quote");
    const double total=double(q.ask_qty)+q.bid_qty;
    const double imb=(q.bid_qty-q.ask_qty)/total;
    const double mid=(q.ask+q.bid)*0.5;
    return {q.ask-q.bid,mid,imb,mid+0.5*(q.ask-q.bid)*imb};
}

int main(int argc,char** argv) {
    using Clock=std::chrono::steady_clock;
    const bool bench=argc==2 && std::string_view(argv[1])=="--bench";
    if (argc>1 && !bench) return 2;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::cout<<std::setprecision(14);
    std::string line;
    i64 count=0, prev_ns=-1;
    std::vector<i64> timings;
    double checksum=0, sumSpread=0;
    try {
        if(!bench) std::cout<<"seq,ns,spread_e4,mid_e4,imbalance,micro_e4\n";
        while(std::getline(std::cin,line)) {
            if(!line.empty() && line.back()=='\r') line.pop_back();
            const auto start=bench?Clock::now():Clock::time_point{};
            const auto q=decode(line);
            if(q.seq!=count+1 || q.ns<0 || q.ns<prev_ns)
                throw std::runtime_error("sequence gap, duplicate or time regression");
            auto f=calculate(q);
            prev_ns=q.ns;
            ++count;
            checksum+=f.micro+f.imbalance;
            sumSpread+=f.spread;
            if(bench) {
                auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
                if(count>1000) timings.push_back(elapsed);
            } else {
                std::cout<<q.seq<<','<<q.ns<<','<<f.spread<<','<<f.mid<<','<<f.imbalance<<','<<f.micro<<'\n';
            }
        }
        if(std::cin.bad() || !count) throw std::runtime_error("missing or unreadable input");
        if(bench) {
            if(timings.empty()) throw std::runtime_error("need more than 1000 events");
            std::sort(timings.begin(),timings.end());
            auto q=[&](double p){return timings[std::size_t(std::ceil(p*timings.size()))-1];};
            std::cout<<"{\"events\":"<<count<<",\"warmup\":1000,\"p50_ns\":"<<q(.5)
                     <<",\"p95_ns\":"<<q(.95)<<",\"p99_ns\":"<<q(.99)
                     <<",\"p999_ns\":"<<q(.999)<<",\"max_ns\":"<<timings.back()
                     <<",\"mean_spread_e4\":"<<sumSpread/count<<",\"checksum\":"<<checksum<<"}\n";
        }
    } catch(const std::exception& e) {
        std::cerr<<"Rejected input at row "<<count+1<<": "<<e.what()<<'\n'; return 1;
    }
}
