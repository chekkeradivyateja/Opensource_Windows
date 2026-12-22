// uvm_rand.inc: solves simple constraints inside the simulator (quick UVM build).
//
// Verilator sends every constrained randomize() to the separate program z3, which costs milliseconds per call.
// uvmfast.py includes this file in a copy of Verilator's verilated_random.cpp. It reads the same constraint text,
// picks random values, and CHECKS them against every constraint before they are used. If it meets something it does
// not know, or finds no solution quickly, it gives up and z3 is asked as usual. So "no solution" is always decided
// and reported by z3. Switch it off for one run with the environment variable UVM_FAST_RAND=0.
#include <algorithm>
#include <cstdlib>
#include <tuple>
#include <unordered_map>
namespace uvm_rand {
using U64 = uint64_t;
using U128 = unsigned __int128;
using Set = std::vector<std::pair<U64, U64>>;  // sorted, separate, inclusive ranges

static inline U64 maskOf(int w) { return w >= 64 ? ~0ULL : (1ULL << w) - 1; }
static inline int64_t sext(U64 v, int w) {
    return w >= 64 ? static_cast<int64_t>(v) : static_cast<int64_t>(v << (64 - w)) >> (64 - w);
}

// ---------------------------------------------------------------- sets of values
static Set full(int w) { return {{0, maskOf(w)}}; }
static Set norm(Set s) {
    std::sort(s.begin(), s.end());
    Set r;
    for (const auto& x : s) {
        if (!r.empty() && (r.back().second == ~0ULL || x.first <= r.back().second + 1)) {
            r.back().second = std::max(r.back().second, x.second);
        } else {
            r.push_back(x);
        }
    }
    return r;
}
static Set inter(const Set& a, const Set& b) {
    Set r;
    for (size_t i = 0, j = 0; i < a.size() && j < b.size();) {
        const U64 lo = std::max(a[i].first, b[j].first), hi = std::min(a[i].second, b[j].second);
        if (lo <= hi) r.emplace_back(lo, hi);
        if (a[i].second < b[j].second) {
            ++i;
        } else {
            ++j;
        }
    }
    return r;
}
static Set uni(Set a, const Set& b) {
    a.insert(a.end(), b.begin(), b.end());
    return norm(std::move(a));
}
static Set others(const Set& a, int w) {  // all values that are not in a
    Set r;
    U64 at = 0;
    for (const auto& x : a) {
        if (x.first > at) r.emplace_back(at, x.first - 1);
        if (x.second >= maskOf(w)) return r;
        at = x.second + 1;
    }
    r.emplace_back(at, maskOf(w));
    return r;
}
static bool has(const Set& s, U64 v) {
    for (const auto& x : s)
        if (v >= x.first && v <= x.second) return true;
    return false;
}
static U128 count(const Set& s) {
    U128 n = 0;
    for (const auto& x : s) n += static_cast<U128>(x.second - x.first) + 1;
    return n;
}
static Set shift(const Set& s, U64 k, int w) {  // all values plus k, modulo 2^w
    const U64 m = maskOf(w);
    k &= m;
    Set r;
    for (const auto& x : s) {
        if (x.first == 0 && x.second == m) return s;
        const U64 lo = (x.first + k) & m, hi = (x.second + k) & m;
        if (lo <= hi) {
            r.emplace_back(lo, hi);
        } else {
            r.emplace_back(lo, m);
            r.emplace_back(0, hi);
        }
    }
    return norm(std::move(r));
}
static Set mirror(const Set& s, int w) {  // ~value
    Set r;
    for (const auto& x : s) r.emplace_back(maskOf(w) - x.second, maskOf(w) - x.first);
    return norm(std::move(r));
}

// ---------------------------------------------------------------- expressions
// clang-format off
enum Op : uint8_t {
    VAR, CNST, NOT, AND, OR, XOR, IMPL, ITE, EQ, DIST, ULT, ULE, UGT, UGE, SLT, SLE, SGT, SGE,
    ADD, SUB, MUL, UDIV, UREM, SDIV, SREM, SHL, LSHR, ASHR, NEG, CAT, EXTR, ZEXT, SEXT
};
// clang-format on
struct Node final {
    Op op;
    int w;  // width; a condition (Bool) counts as one bit
    int a = -1, b = -1, c = -1;  // operands
    int lo = 0;  // EXTR: lowest bit
    U64 k = 0;  // CNST: value, VAR: number
    U64 vars = 0;  // used variables, one bit each (bit 63 = number 63 and above)
    bool missing = false;  // uses an array element that does not exist, such as q[-1]
};
struct Expr final {
    bool ok = false;
    std::vector<Node> n;
    std::vector<int> conj;  // the conditions that must all be true
    std::vector<std::string> names;  // variables: name, or name + '\1' + array index
    std::vector<int> widths;
    std::vector<std::pair<bool, Set>> unary;  // for conditions with one variable: complete?, allowed values
};
static inline U64 bitOf(int v) { return 1ULL << std::min(v, 63); }

template <typename WidthFn>
class Parser final {
    const std::string& s;
    size_t p = 0;
    Expr& e;
    const WidthFn& widthOf;
    bool fail = false;
    int depth = 0;

    int bad() {
        fail = true;
        return 0;
    }
    char peek() {
        while (p < s.size() && std::isspace(static_cast<unsigned char>(s[p]))) ++p;
        return p < s.size() ? s[p] : '\0';
    }
    std::string tok() {
        const char c = peek();
        if (!c) return "";
        if (c == '(' || c == ')') return std::string(1, s[p++]);
        const size_t b = p;
        while (p < s.size() && s[p] != '(' && s[p] != ')' && !std::isspace(static_cast<unsigned char>(s[p]))) ++p;
        return s.substr(b, p - b);
    }
    int add(Node n) {
        if (fail || n.w < 1 || n.w > 64 || e.n.size() > 6000) return bad();
        for (const int k : {n.a, n.b, n.c})
            if (k >= 0) {
                n.vars |= e.n[k].vars;
                n.missing |= e.n[k].missing;
            }
        e.n.push_back(n);
        return static_cast<int>(e.n.size()) - 1;
    }
    int node(Op op, int w, int a = -1, int b = -1, int c = -1) {
        Node n{op, w};
        n.a = a;
        n.b = b;
        n.c = c;
        return add(n);
    }
    int constant(U64 v, int w) {
        if (w < 1 || w > 64) return bad();
        Node n{CNST, w};
        n.k = v & maskOf(w);
        return add(n);
    }
    int variable(const std::string& name) {
        size_t i = 0;
        while (i < e.names.size() && e.names[i] != name) ++i;
        if (i == e.names.size()) {
            const int w = widthOf(name);
            if (w < 0) {
                Node n{CNST, -w};
                n.missing = true;
                return add(n);
            }
            if (w < 1 || w > 64) return bad();
            e.names.push_back(name);
            e.widths.push_back(w);
        }
        Node n{VAR, e.widths[i]};
        n.k = i;
        n.vars = bitOf(static_cast<int>(i));
        return add(n);
    }
    int atom(const std::string& t) {
        if (t == "true") return constant(1, 1);
        if (t == "false") return constant(0, 1);
        if (t.size() > 2 && t[0] == '#' && (t[1] == 'x' || t[1] == 'b')) {
            const int per = t[1] == 'x' ? 4 : 1;
            return constant(std::strtoull(t.c_str() + 2, nullptr, per == 4 ? 16 : 2), static_cast<int>(t.size() - 2) * per);
        }
        if (t.empty() || t == ")" || t[0] == '#' || std::isdigit(static_cast<unsigned char>(t[0]))) return bad();
        return variable(t);
    }
    int number() {
        const std::string t = tok();
        if (t.empty() || t.size() > 9 || t.find_first_not_of("0123456789") != std::string::npos) return bad();
        return std::atoi(t.c_str());
    }
    bool close() {
        if (tok() != ")") fail = true;
        return !fail;
    }
    int expr() {
        if (fail || ++depth > 400) return bad();
        const int r = expr2();
        --depth;
        return fail ? 0 : r;
    }
    int expr2() {
        std::string t = tok();
        if (t != "(") return atom(t);
        if (peek() == '(') {  // ((_ extract h l) x) and similar
            tok();
            if (tok() != "_") return bad();
            const std::string f = tok();
            const int h = number(), l = f == "extract" ? number() : 0;
            if (!close()) return 0;
            const int x = expr();
            if (!close()) return 0;
            const int w = e.n[x].w;
            if (f == "extract") {
                if (l > h || h >= w) return bad();
                Node n{EXTR, h - l + 1};
                n.a = x;
                n.lo = l;
                return add(n);
            }
            if (f == "zero_extend") return h ? node(ZEXT, w + h, x) : x;
            if (f == "sign_extend") return h ? node(SEXT, w + h, x) : x;
            if (f == "repeat" && h >= 1 && h <= 64) {
                int r = x;
                for (int i = 1; !fail && i < h; ++i) r = node(CAT, e.n[r].w + w, r, x);
                return r;
            }
            return bad();
        }
        t = tok();
        if (t == "_") {  // (_ bv5 32)
            const std::string v = tok();
            const int w = number();
            if (!close() || v.size() < 3 || v.size() > 21 || v.compare(0, 2, "bv") != 0) return bad();
            return constant(std::strtoull(v.c_str() + 2, nullptr, 10), w);
        }
        if (t == "select") {
            const std::string name = tok();
            if (name == "(") return bad();
            const int i = expr();
            if (!close() || e.n[i].op != CNST || e.n[i].w > 32) return bad();
            return variable(name + '\1' + std::to_string(e.n[i].k));
        }
        std::vector<int> a;
        while (!fail && peek() != ')') a.push_back(expr());
        if (!close() || a.empty()) return bad();
        const auto W = [&](size_t i) { return e.n[a[i]].w; };
        const size_t n = a.size();
        if (t == "__Vbv" || t == "__Vbool") return n == 1 && W(0) == 1 ? a[0] : bad();
        if (t == "not" || t == "bvnot") return n == 1 ? node(NOT, W(0), a[0]) : bad();
        if (t == "bvneg") return n == 1 ? node(NEG, W(0), a[0]) : bad();
        // 'if (i > 0) q[i] > q[i-1]' is written with a known condition: keep only the part that counts
        if (t == "=>" && n == 2 && e.n[a[0]].op == CNST && !e.n[a[0]].missing && W(0) == 1 && W(1) == 1) return e.n[a[0]].k ? a[1] : constant(1, 1);
        if (t == "ite" && n == 3 && e.n[a[0]].op == CNST && !e.n[a[0]].missing && W(1) == W(2)) return a[e.n[a[0]].k ? 1 : 2];
        if (t == "ite") return n == 3 && W(0) == 1 && W(1) == W(2) ? node(ITE, W(1), a[0], a[1], a[2]) : bad();
        if (t == "concat") {
            int r = a[0];
            for (size_t i = 1; !fail && i < n; ++i) r = node(CAT, e.n[r].w + W(i), r, a[i]);
            return r;
        }
        for (size_t i = 1; i < n; ++i)
            if (W(i) != W(0)) return bad();
        if (t == "distinct") {
            if (n > 40) return bad();
            int r = -1;
            for (size_t i = 0; i < n; ++i)
                for (size_t j = i + 1; j < n; ++j) {
                    const int d = node(DIST, 1, a[i], a[j]);
                    r = r < 0 ? d : node(AND, 1, r, d);
                }
            return r < 0 ? constant(1, 1) : r;
        }
        // clang-format off
        static const std::unordered_map<std::string, Op> chain{
            {"and", AND}, {"or", OR}, {"xor", XOR}, {"bvand", AND}, {"bvor", OR}, {"bvxor", XOR}, {"bvadd", ADD}, {"bvmul", MUL}};
        static const std::unordered_map<std::string, Op> pair{
            {"bvsub", SUB}, {"bvudiv", UDIV}, {"bvurem", UREM}, {"bvsdiv", SDIV}, {"bvsrem", SREM}, {"bvshl", SHL}, {"bvlshr", LSHR},
            {"bvashr", ASHR}};
        static const std::unordered_map<std::string, Op> cmp{
            {"=", EQ}, {"=>", IMPL}, {"bvult", ULT}, {"bvule", ULE}, {"bvugt", UGT}, {"bvuge", UGE}, {"bvslt", SLT}, {"bvsle", SLE},
            {"bvsgt", SGT}, {"bvsge", SGE}};
        // clang-format on
        auto it = chain.find(t);
        if (it != chain.end()) {
            int r = a[0];
            for (size_t i = 1; i < n; ++i) r = node(it->second, W(0), r, a[i]);
            return r;
        }
        if (n != 2) return bad();
        it = pair.find(t);
        if (it != pair.end()) return node(it->second, W(0), a[0], a[1]);
        it = cmp.find(t);
        if (it == cmp.end() || (it->second == IMPL && W(0) != 1)) return bad();
        return node(it->second, 1, a[0], a[1]);
    }
    void conditions(int i) {
        if (e.n[i].op == AND) {
            conditions(e.n[i].a);
            conditions(e.n[i].b);
        } else {
            e.conj.push_back(i);
        }
    }

public:
    Parser(const std::string& text, Expr& out, const WidthFn& fn)
        : s{text}
        , e{out}
        , widthOf{fn} {
        const int r = expr();
        e.ok = !fail && peek() == '\0' && e.n[r].w == 1 && !e.n[r].missing;
        if (e.ok) conditions(r);
        e.unary.resize(e.conj.size());
    }
};

static U64 eval(const Expr& e, int i, const U64* v) {
    const Node& n = e.n[i];
    if (n.op == VAR) return v[n.k];
    if (n.op == CNST) return n.k;
    const U64 m = maskOf(n.w), a = eval(e, n.a, v);
    const int w = e.n[n.a].w;
    switch (n.op) {
    case NOT: return ~a & m;
    case NEG: return (0 - a) & m;
    case ZEXT: return a;
    case SEXT: return static_cast<U64>(sext(a, w)) & m;
    case EXTR: return (a >> n.lo) & m;
    case ITE: return eval(e, a ? n.b : n.c, v);
    case IMPL: return a ? eval(e, n.b, v) : 1;
    case AND: return a ? a & eval(e, n.b, v) : 0;
    case OR: return a == m ? m : a | eval(e, n.b, v);
    default: break;
    }
    const U64 b = eval(e, n.b, v);
    switch (n.op) {
    case XOR: return a ^ b;
    case EQ: return a == b;
    case DIST: return a != b;
    case ULT: return a < b;
    case ULE: return a <= b;
    case UGT: return a > b;
    case UGE: return a >= b;
    case SLT: return sext(a, w) < sext(b, w);
    case SLE: return sext(a, w) <= sext(b, w);
    case SGT: return sext(a, w) > sext(b, w);
    case SGE: return sext(a, w) >= sext(b, w);
    case ADD: return (a + b) & m;
    case SUB: return (a - b) & m;
    case MUL: return (a * b) & m;
    case UDIV: return b ? a / b : m;
    case UREM: return b ? a % b : a;
    case SDIV:
        if (!b) return sext(a, w) >= 0 ? m : 1;
        return b == m ? (0 - a) & m : static_cast<U64>(sext(a, w) / sext(b, w)) & m;
    case SREM: return !b ? a : b == m ? 0 : static_cast<U64>(sext(a, w) % sext(b, w)) & m;
    case SHL: return b >= static_cast<U64>(n.w) ? 0 : (a << b) & m;
    case LSHR: return b >= static_cast<U64>(n.w) ? 0 : a >> b;
    case ASHR: return static_cast<U64>(sext(a, w) >> std::min<U64>(b, 63)) & m;
    case CAT: return (a << e.n[n.b].w) | b;
    default: return 0;
    }
}

// Which values of variable x make a condition true, all other variables being known? The answer may contain too many
// values (then the function returns false, and the condition must still be checked), but it never misses one.
struct Solve final {
    const Expr& e;
    const U64* v;
    const int x;

    bool uses(int i) const { return e.n[i].vars & bitOf(x); }
    // the values of x for which expression i lies in t
    bool pull(int i, Set t, Set& out) const {
        const Node& n = e.n[i];
        if (n.op == VAR) {
            if (static_cast<int>(n.k) != x) return false;
            out = std::move(t);
            return true;
        }
        if (n.op == ZEXT) return pull(n.a, inter(t, full(e.n[n.a].w)), out);
        if (n.op == SEXT) {
            const int w = e.n[n.a].w;
            const U64 half = 1ULL << (w - 1), top = maskOf(n.w) - maskOf(w);
            Set r = inter(t, {{0, half - 1}});
            for (const auto& s : inter(t, {{top + half, maskOf(n.w)}})) r.emplace_back(s.first - top, s.second - top);
            return pull(n.a, norm(std::move(r)), out);
        }
        if (n.op == NOT) return pull(n.a, mirror(t, n.w), out);
        if (n.op == NEG) return pull(n.a, shift(mirror(t, n.w), 1, n.w), out);
        if (n.op == ADD || n.op == SUB || n.op == XOR) {
            const bool left = uses(n.a);
            if (left && uses(n.b)) return false;
            const U64 k = eval(e, left ? n.b : n.a, v);
            const int in = left ? n.a : n.b;
            if (n.op == ADD) return pull(in, shift(t, 0 - k, n.w), out);
            if (n.op == SUB) return pull(in, left ? shift(t, k, n.w) : shift(mirror(t, n.w), k + 1, n.w), out);
            if (t.size() == 1 && t[0].first == t[0].second) {
                const U64 r = t[0].first ^ k;
                return pull(in, {{r, r}}, out);
            }
        }
        return false;
    }
    static Set below(U64 c, bool orEqual, bool isSigned, int w) {  // all y with y < c, or y <= c
        const U64 half = isSigned ? 1ULL << (w - 1) : 0;
        c = (c + half) & maskOf(w);
        Set r;
        if (orEqual) {
            r = {{0, c}};
        } else if (c) {
            r = {{0, c - 1}};
        }
        return half ? shift(r, half, w) : r;
    }
    bool truth(int i, Set& out) const {
        const int xw = e.widths[x];
        const auto any = [&] {
            out = full(xw);
            return false;
        };
        if (!uses(i)) {
            out = eval(e, i, v) ? full(xw) : Set{};
            return true;
        }
        const Node& n = e.n[i];
        if (n.w != 1) return any();
        Set a, b, c;
        switch (n.op) {
        case NOT:
            if (!truth(n.a, a)) return any();
            out = others(a, xw);
            return true;
        case AND: {
            const bool p = truth(n.a, a), q = truth(n.b, b);
            out = inter(a, b);
            return p && q;
        }
        case OR: {
            const bool p = truth(n.a, a), q = truth(n.b, b);
            out = uni(a, b);
            return p && q;
        }
        case IMPL: {
            const bool p = truth(n.a, a), q = truth(n.b, b);
            if (!p) return any();
            out = uni(others(a, xw), b);
            return q;
        }
        case ITE: {
            const bool p = truth(n.a, a), q = truth(n.b, b), r = truth(n.c, c);
            out = p ? uni(inter(a, b), inter(others(a, xw), c)) : uni(b, c);
            return p && q && r;
        }
        default: break;
        }
        if (n.op < EQ || n.op > SGE) {  // a one-bit value: true if it is 1
            if (pull(i, {{1, 1}}, out)) return true;
            return any();
        }
        const int w = e.n[n.a].w;
        const bool left = uses(n.a);
        if (left && uses(n.b)) return any();
        const U64 k = eval(e, left ? n.b : n.a, v);
        const bool sg = n.op >= SLT;
        Set t;
        switch (n.op) {
        case EQ: t = {{k, k}}; break;
        case DIST: t = others({{k, k}}, w); break;
        case ULT:
        case SLT: t = left ? below(k, false, sg, w) : others(below(k, true, sg, w), w); break;
        case ULE:
        case SLE: t = left ? below(k, true, sg, w) : others(below(k, false, sg, w), w); break;
        case UGT:
        case SGT: t = left ? others(below(k, true, sg, w), w) : below(k, false, sg, w); break;
        default: t = left ? others(below(k, false, sg, w), w) : below(k, true, sg, w); break;
        }
        const int side = left ? n.a : n.b;
        if (w == 1) {  // a condition compared with a known condition
            if (!truth(side, a)) return any();
            const bool one = has(t, 1), zero = has(t, 0);
            out = one && zero ? full(xw) : one ? a : zero ? others(a, xw) : Set{};
            return true;
        }
        if (pull(side, std::move(t), out)) return true;
        return any();
    }
    // some bits of x have a fixed value: x[1:0] == 0, x % 4 == 0, (x & mask) == value
    bool fixed(int i, U64& mask, U64& val) const {
        const Node& n = e.n[i];
        if (n.op != EQ || uses(n.a) == uses(n.b)) return false;
        const bool left = uses(n.a);
        const U64 k = eval(e, left ? n.b : n.a, v);
        int s = left ? n.a : n.b;
        while (e.n[s].op == ZEXT) s = e.n[s].a;
        const Node& f = e.n[s];
        U64 m = maskOf(f.w);
        int in = f.a, sh = 0;
        if (f.op == EXTR) {
            sh = f.lo;
        } else if (f.op == UREM && !uses(f.b)) {
            const U64 d = eval(e, f.b, v);
            if (!d || (d & (d - 1))) return false;
            m = d - 1;
        } else if (f.op == AND && uses(f.a) != uses(f.b)) {
            m = eval(e, uses(f.a) ? f.b : f.a, v);
            in = uses(f.a) ? f.a : f.b;
        } else {
            return false;
        }
        while (e.n[in].op == ZEXT) in = e.n[in].a;
        if (e.n[in].op != VAR || static_cast<int>(e.n[in].k) != x || (k & ~m)) return false;
        mask = (m << sh) & maskOf(e.n[in].w);
        val = k << sh;
        return (val >> sh) == k && !(val & ~mask);
    }
};

// ---------------------------------------------------------------- one randomize() call
struct Slot final {  // one variable, or one element of an array
    void* datap;
    int width;
    U64 value = 0;
    Set set;  // values allowed by the conditions that use only this variable
    U64 fmask = 0, fval = 0;  // bits with a fixed value
    const std::set<U64>* usedp = nullptr;  // randc: values already used in this cycle
    int layer = 0;
    bool frozen = false;  // rand_mode(0): keeps its value
    bool known = false;
    bool fits(U64 v) const { return (v & fmask) == fval && !(usedp && usedp->count(v)); }
};
struct Cond final {
    const Expr* ep;
    int node;
    const std::vector<int>* mapp;  // variable of the expression -> slot
    std::vector<int> vars;  // variables of the expression used here
    bool done = false;  // completely covered by Slot::set and the fixed bits
};

static U64 rand64(VlRNG& rngr) {
    const U64 hi = VL_RANDOM_RNG_I(rngr);
    return hi << 32 | static_cast<U64>(VL_RANDOM_RNG_I(rngr));
}
template <typename Fn>
static bool pickFrom(VlRNG& rngr, const Set& s, U64& out, const Fn& good, int tries) {
    const U128 n = count(s);
    if (!n) return false;
    for (int i = 0; i < tries; ++i) {
        U64 r = rand64(rngr);
        if (n <= ~0ULL) r %= static_cast<U64>(n);
        for (const auto& x : s) {
            if (r <= x.second - x.first) {
                r += x.first;
                break;
            }
            r -= x.second - x.first + 1;
        }
        if (good(r)) {
            out = r;
            return true;
        }
    }
    if (n > 4096) return false;
    std::vector<U64> left;  // few values: look at all of them, and take one of those that fit
    for (const auto& x : s)
        for (U64 r = x.first;; ++r) {
            U64 v = r;
            if (good(v) && v == r) left.push_back(r);
            if (r == x.second) break;
        }
    if (left.empty()) return false;
    out = left[rand64(rngr) % left.size()];
    return true;
}
static bool pick(VlRNG& rngr, const Set& s, const Slot& t, U64& out) {
    const auto good = [&](U64& r) {
        if (t.fmask && (r & t.fmask) != t.fval) {
            r = (r & ~t.fmask) | t.fval;
            if (!has(s, r)) return false;
        }
        return t.fits(r);
    };
    return pickFrom(rngr, s, out, good, 24);
}

enum Result : uint8_t {
    UNKNOWN,  // gave up: ask z3
    SOLVED,  // the variables have their new values
    NONE,  // there is surely no solution
    CYCLE_END  // no solution, because a randc variable has used all its values
};

// layersp: names that must be solved first (solve ... before), or null
template <typename Vars, typename ArrVars, typename Frozen>
static Result solve(VlRNG& rngr, const Vars& vars, const ArrVars& arrVars, const Frozen& frozen, const std::vector<const std::string*>& texts,
                  const std::set<std::string>& randc, const std::map<std::string, std::set<U64>>& used,
                  const std::vector<std::vector<std::string>>* layersp) {
    // ---- variables: every one gets a new value, also those that no constraint names
    std::vector<Slot> slots;
    std::unordered_map<std::string, int> slotOf;
    for (const auto& it : vars) {
        const auto& var = *it.second;
        const int w = var.width();
        if (w < 1 || w > 64) return UNKNOWN;
        const bool isFrozen = frozen(it.first, var);
        const auto addSlot = [&](const std::string& name, void* datap) {
            Slot t{datap, w};
            t.set = full(w);
            t.frozen = isFrozen;
            slotOf.emplace(name, static_cast<int>(slots.size()));
            slots.push_back(std::move(t));
        };
        if (var.dimension() == 0) {
            addSlot(it.first, var.datap(0));
            if (randc.count(it.first)) {
                const auto u = used.find(it.first);
                if (u != used.end()) slots.back().usedp = &u->second;
            }
            continue;
        }
        if (var.dimension() != 1 || randc.count(it.first)) return UNKNOWN;
        for (int i = 0;; ++i) {
            const auto a = arrVars.find(it.first + std::to_string(i));
            if (a == arrVars.end()) break;
            if (a->second->m_indices.size() != 1 || slots.size() > 600) return UNKNOWN;
            addSlot(it.first + '\1' + std::to_string(a->second->m_indices[0]), a->second->m_datap);
        }
    }
    if (layersp) {
        const int n = static_cast<int>(layersp->size());
        for (int i = 0; i < n; ++i)
            for (const auto& name : (*layersp)[i]) {
                const auto s = slotOf.find(name);
                if (s == slotOf.end()) return UNKNOWN;
                slots[s->second].layer = i - n;
            }
    }
    // ---- constraints: each different text is read only once
    static std::unordered_map<std::string, std::shared_ptr<Expr>> s_known;
    if (s_known.size() > 5000) s_known.clear();
    const auto widthOf = [&](const std::string& n) {
        const auto s = slotOf.find(n);
        if (s != slotOf.end()) return slots[s->second].width;
        const auto v = vars.find(n.substr(0, n.find('\1')));  // element outside the array: the width, negative
        return n.find('\1') == std::string::npos || v == vars.end() ? 0 : -v->second->width();
    };
    std::vector<std::shared_ptr<Expr>> exprs;
    std::vector<std::vector<int>> maps(texts.size());
    std::vector<Cond> conds;
    for (size_t t = 0; t < texts.size(); ++t) {
        std::shared_ptr<Expr>& xp = s_known[*texts[t]];
        bool fresh = !xp || !xp->ok;
        for (size_t i = 0; !fresh && i < xp->names.size(); ++i) fresh = widthOf(xp->names[i]) != xp->widths[i];
        if (fresh) {
            xp = std::make_shared<Expr>();
            Parser<decltype(widthOf)>{*texts[t], *xp, widthOf};
        }
        Expr& e = *xp;
        if (!e.ok || e.names.size() > 63) return UNKNOWN;
        exprs.push_back(xp);
        for (const std::string& n : e.names) {
            maps[t].push_back(slotOf.at(n));
            if (slots[maps[t].back()].frozen) return UNKNOWN;
        }
        for (size_t c = 0; c < e.conj.size(); ++c) {
            Cond d{&e, e.conj[c], &maps[t]};
            for (int i = 0; i < static_cast<int>(e.names.size()); ++i)
                if (e.n[d.node].vars & bitOf(i)) d.vars.push_back(i);
            if (d.vars.empty()) {
                if (!eval(e, d.node, nullptr)) return NONE;
                continue;
            }
            if (d.vars.size() == 1) {
                const int x = d.vars[0];
                Slot& s = slots[maps[t][x]];
                auto& u = e.unary[c];
                const Solve sv{e, nullptr, x};
                if (u.second.empty()) {
                    u.first = sv.truth(d.node, u.second);
                    if (!u.first && s.width <= 12) {  // narrow: try every value once
                        std::vector<U64> v(e.names.size());
                        Set all;
                        for (U64 k = 0; k <= maskOf(s.width); ++k) {
                            v[x] = k;
                            if (eval(e, d.node, v.data())) all.emplace_back(k, k);
                        }
                        u = {true, norm(std::move(all))};
                    }
                }
                s.set = inter(s.set, u.second);
                if (s.set.empty()) return NONE;
                d.done = u.first;
                U64 m, k;
                if (!d.done && sv.fixed(d.node, m, k)) {
                    if ((s.fval ^ k) & s.fmask & m) return NONE;
                    s.fmask |= m;
                    s.fval |= k;
                    d.done = true;
                }
            }
            if (!d.done) conds.push_back(std::move(d));
        }
    }
    for (const Slot& s : slots) {
        if (!s.usedp || count(s.set) > 4096) continue;
        bool left = false;
        for (const auto& x : s.set)
            for (U64 v = x.first; !left && v <= x.second; ++v) left = s.fits(v);
        if (!left) return CYCLE_END;
    }
    // ---- order: 'solve before' first, then narrow control variables, then the others
    std::vector<int> order(slots.size());
    std::vector<IData> key(slots.size());
    for (size_t i = 0; i < slots.size(); ++i) order[i] = static_cast<int>(i);
    const auto rank = [&](int i) { return std::make_tuple(slots[i].layer, slots[i].width > 4, key[i], i); };
    const auto shuffle = [&](bool natural) {  // natural: array elements in the order of their index
        for (IData& k : key) k = natural ? 0 : VL_RANDOM_RNG_I(rngr);
        std::sort(order.begin(), order.end(), [&](int a, int b) { return rank(a) < rank(b); });
    };
    shuffle(false);
    size_t lead = 0;  // these keep their value while the others are tried
    while (lead < order.size() && (slots[order[lead]].layer < 0 || slots[order[lead]].width <= 4)) ++lead;
    std::vector<std::vector<int>> condsOf(slots.size());
    for (size_t c = 0; c < conds.size(); ++c)
        for (const int x : conds[c].vars) condsOf[(*conds[c].mapp)[x]].push_back(static_cast<int>(c));

    std::vector<U64> env;
    const auto load = [&](const Cond& c) {
        env.resize(c.mapp->size());
        for (const int x : c.vars) env[x] = slots[(*c.mapp)[x]].value;
        return env.data();
    };
    const auto holds = [&](const Cond& c) { return eval(*c.ep, c.node, load(c)) != 0; };
    // give one variable a value, so that every condition without other unknown variables is true
    const auto choose = [&](int si) {
        Slot& s = slots[si];
        Set set = s.set;
        std::vector<const Cond*> check;
        for (const int ci : condsOf[si]) {
            const Cond& c = conds[ci];
            int x = -1;
            bool ready = true;
            for (const int y : c.vars) {
                const int o = (*c.mapp)[y];
                if (o == si) {
                    x = y;
                } else {
                    ready = ready && slots[o].known;
                }
            }
            if (!ready) continue;
            Set r;
            const Solve sv{*c.ep, load(c), x};
            if (!sv.truth(c.node, r)) check.push_back(&c);
            set = inter(set, r);
            if (set.empty()) return false;
        }
        if (check.empty()) {
            if (!pick(rngr, set, s, s.value)) return false;
        } else {
            const auto good = [&](U64& r) {
                r = (r & ~s.fmask) | s.fval;
                if (!has(set, r) || !s.fits(r)) return false;
                s.value = r;
                for (const Cond* const cp : check)
                    if (!holds(*cp)) return false;
                return true;
            };
            U64 r;
            if (!pickFrom(rngr, set, r, good, 40)) return false;
            s.value = r;
        }
        s.known = true;
        return true;
    };
    for (int round = 0; round < 60; ++round) {
        if (round) shuffle(round & 1);
        for (Slot& s : slots) s.known = false;
        bool good = true;
        for (size_t i = 0; good && i < lead; ++i) good = choose(order[i]);
        if (!good) continue;
        // all other variables at once: every solution is equally likely
        bool found = false;
        for (int i = 0; !found && i < 40; ++i) {
            found = true;
            for (size_t k = lead; found && k < order.size(); ++k) {
                Slot& s = slots[order[k]];
                found = pick(rngr, s.set, s, s.value);
            }
            for (size_t c = 0; found && c < conds.size(); ++c) found = holds(conds[c]);
        }
        // else one after the other, each fitting to those before
        for (size_t i = lead; !found && good && i < order.size(); ++i) good = choose(order[i]);
        if (!found && !good) continue;
        // last check of every constraint, independent of all shortcuts above
        for (size_t t = 0; t < exprs.size(); ++t) {
            env.resize(maps[t].size());
            for (size_t i = 0; i < maps[t].size(); ++i) env[i] = slots[maps[t][i]].value;
            for (const int c : exprs[t]->conj)
                if (!eval(*exprs[t], c, env.data())) return UNKNOWN;
        }
        for (const Slot& s : slots)
            if (!s.fits(s.value) || (s.value & ~maskOf(s.width))) return UNKNOWN;
        for (const Slot& s : slots) {
            if (s.frozen) continue;
            if (s.width <= VL_BYTESIZE) {
                *static_cast<CData*>(s.datap) = static_cast<CData>(s.value);
            } else if (s.width <= VL_SHORTSIZE) {
                *static_cast<SData*>(s.datap) = static_cast<SData>(s.value);
            } else if (s.width <= VL_IDATASIZE) {
                *static_cast<IData*>(s.datap) = static_cast<IData>(s.value);
            } else {
                *static_cast<QData*>(s.datap) = s.value;
            }
        }
        return SOLVED;
    }
    return UNKNOWN;
}

// All of one randomize() call: constraints, then soft constraints (the last one has the highest priority; those that
// contradict are left out), and a new randc cycle when all values were used.
template <typename Vars, typename ArrVars, typename Frozen>
static bool randomize(VlRNG& rngr, const Vars& vars, const ArrVars& arrVars, const Frozen& frozen, const std::vector<std::string>& hard,
                      const std::vector<std::string>& unique, const std::vector<std::string>& soft,
                      const std::set<std::string>& randc, std::map<std::string, std::set<U64>>& used,
                      const std::vector<std::vector<std::string>>& layers) {
    static const bool off = [] {
        const char* const p = std::getenv("UVM_FAST_RAND");
        return p && *p == '0';
    }();
    if (off) return false;
    std::vector<const std::string*> must;
    for (const auto& c : hard) must.push_back(&c);
    for (const auto& c : unique) must.push_back(&c);
    const auto run = [&](const std::vector<const std::string*>& t) {
        return solve(rngr, vars, arrVars, frozen, t, randc, used, layers.empty() ? nullptr : &layers);
    };
    std::vector<const std::string*> all = must;
    for (const auto& c : soft) all.push_back(&c);
    Result r = run(all);
    if (r == SOLVED || r == UNKNOWN) return r == SOLVED;
    if (!soft.empty()) r = run(must);
    if (r == CYCLE_END) {
        used.clear();
        r = run(all);
        if (r == SOLVED || r == UNKNOWN) return r == SOLVED;
        if (!soft.empty()) r = run(must);
    }
    if (r != SOLVED) return false;
    for (auto it = soft.rbegin(); it != soft.rend(); ++it) {
        must.push_back(&*it);
        r = run(must);
        if (r == UNKNOWN) return false;
        if (r != SOLVED) must.pop_back();
    }
    return true;
}
}  // namespace uvm_rand
