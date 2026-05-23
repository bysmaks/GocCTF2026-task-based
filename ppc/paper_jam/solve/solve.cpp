#include <bits/stdc++.h>

using namespace std;

static constexpr int DESKS = 16;
static constexpr int TRAYS = 16;
static constexpr int STAMPS = 8;
static constexpr int MOODS = 16;
static constexpr int STATE_COUNT = DESKS * TRAYS * STAMPS * MOODS;

int rol4(int value) {
    return ((value << 1) & 0xF) | (value >> 3);
}

int ror4(int value) {
    return (value >> 1) | ((value & 1) << 3);
}

int popcount4(int value) {
    return __builtin_popcount(static_cast<unsigned>(value & 0xF));
}

int encode_state(int d, int t, int s, int m) {
    return (((d * TRAYS + t) * STAMPS + s) * MOODS + m);
}

array<int, 4> decode_state(int state) {
    int m = state % MOODS;
    state /= MOODS;
    int s = state % STAMPS;
    state /= STAMPS;
    int t = state % TRAYS;
    int d = state / TRAYS;
    return {d, t, s, m};
}

string format_state(int state) {
    auto [d, t, s, m] = decode_state(state);
    string out = "0000";
    const char *hex = "0123456789ABCDEF";
    out[0] = hex[d];
    out[1] = hex[t];
    out[2] = hex[s];
    out[3] = hex[m];
    return out;
}

int parse_nibble(char c) {
    if ('0' <= c && c <= '9') {
        return c - '0';
    }
    return 10 + (c - 'A');
}

int parse_state(const string &code) {
    int d = parse_nibble(code[0]);
    int t = parse_nibble(code[1]);
    int s = parse_nibble(code[2]);
    int m = parse_nibble(code[3]);
    return encode_state(d, t, s, m);
}

int apply_op(const string &name, int state) {
    auto [d, t, s, m] = decode_state(state);
    int nd = 0;
    int nt = 0;
    int ns = 0;
    int nm = 0;

    if (name == "FORWARD") {
        nd = (d + t + 1) & 0xF;
        nt = rol4(t ^ m);
        ns = (s + (d & 7) + 1) & 7;
        nm = (m + s + 3) & 0xF;
    } else if (name == "REJECT") {
        nd = d ^ 0xB;
        nt = (t + 5) & 0xF;
        ns = s ^ (m & 7);
        nm = ror4(m) ^ (d & 3);
    } else if (name == "STAMP_RED") {
        nd = (d + 3) & 0xF;
        nt = t ^ ((s << 1) & 0xF);
        ns = (s + 3) & 7;
        nm = m ^ d;
    } else if (name == "STAMP_BLUE") {
        nd = rol4(d ^ 0x6);
        nt = (t + m + 1) & 0xF;
        ns = s ^ ((t >> 1) & 7);
        nm = (m + 9) & 0xF;
    } else if (name == "ESCALATE") {
        nd = t;
        nt = (d + m) & 0xF;
        ns = (s + popcount4(d & t)) & 7;
        nm = rol4(m ^ d);
    } else if (name == "ARCHIVE") {
        nd = (d + 8) & 0xF;
        nt = ror4(t ^ 0xC);
        ns = (s + 7) & 7;
        nm = (m + t + 2) & 0xF;
    } else if (name == "LOOPBACK") {
        nd = m;
        nt = d;
        ns = (s + 2) & 7;
        nm = t;
    } else if (name == "COUNTERSIGN") {
        nd = d ^ t;
        nt = t ^ m;
        ns = (s + ((d ^ m) & 7)) & 7;
        nm = (m + d + 4) & 0xF;
    } else if (name == "PANIC") {
        nd = rol4((d + s) & 0xF);
        nt = rol4((t + d) & 0xF);
        ns = s ^ 7;
        nm = m ^ 0xF;
    } else if (name == "COFFEE") {
        nd = (d + 1) & 0xF;
        nt = (t + 2) & 0xF;
        ns = (s + (m & 1)) & 7;
        nm = rol4((m + 1) & 0xF);
    } else {
        throw runtime_error("unknown op: " + name);
    }

    return encode_state(nd, nt, ns, nm);
}

using Transform = vector<uint16_t>;

Transform make_identity() {
    Transform result(STATE_COUNT);
    iota(result.begin(), result.end(), 0);
    return result;
}

Transform compose(const Transform &after, const Transform &before) {
    Transform result(STATE_COUNT);
    for (int i = 0; i < STATE_COUNT; ++i) {
        result[i] = after[before[i]];
    }
    return result;
}

struct Command {
    string type;
    string action;
    int macro_id = -1;
    long long repeat = 0;
};

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    istream *input = &cin;
    ifstream file;
    if (argc == 2) {
        file.open(argv[1]);
        input = &file;
    }

    int ops = 0;
    int macros = 0;
    int queries = 0;
    *input >> ops >> macros >> queries;

    vector<string> op_names(ops);
    for (int i = 0; i < ops; ++i) {
        *input >> op_names[i];
    }

    unordered_map<string, Transform> primitive;
    for (const string &name : op_names) {
        Transform transform(STATE_COUNT);
        for (int state = 0; state < STATE_COUNT; ++state) {
            transform[state] = static_cast<uint16_t>(apply_op(name, state));
        }
        primitive.emplace(name, move(transform));
    }

    vector<vector<Command>> definitions(macros);
    for (int i = 0; i < macros; ++i) {
        string marker;
        int macro_id = 0;
        int length = 0;
        *input >> marker >> macro_id >> length;
        definitions[macro_id].reserve(length);
        for (int j = 0; j < length; ++j) {
            string type;
            *input >> type;
            Command command;
            command.type = type;
            if (type == "DO") {
                *input >> command.action;
            } else if (type == "USE") {
                *input >> command.macro_id;
            } else if (type == "REP") {
                *input >> command.repeat >> command.macro_id;
            }
            definitions[macro_id].push_back(command);
        }
    }

    vector<Transform> compiled(macros);
    vector<vector<Transform>> power_cache(macros);

    auto get_power = [&](int macro_id, long long exponent) -> Transform {
        if (exponent == 0) {
            return make_identity();
        }
        auto &powers = power_cache[macro_id];
        if (powers.empty()) {
            powers.push_back(compiled[macro_id]);
        }
        int need_bits = 0;
        long long value = exponent;
        while (value > 0) {
            ++need_bits;
            value >>= 1;
        }
        while (static_cast<int>(powers.size()) < need_bits) {
            powers.push_back(compose(powers.back(), powers.back()));
        }

        Transform result = make_identity();
        int bit = 0;
        long long current = exponent;
        while (current > 0) {
            if (current & 1LL) {
                result = compose(powers[bit], result);
            }
            current >>= 1;
            ++bit;
        }
        return result;
    };

    for (int i = 0; i < macros; ++i) {
        Transform current = make_identity();
        for (const Command &command : definitions[i]) {
            if (command.type == "DO") {
                current = compose(primitive.at(command.action), current);
            } else if (command.type == "USE") {
                current = compose(compiled[command.macro_id], current);
            } else if (command.type == "REP") {
                current = compose(get_power(command.macro_id, command.repeat), current);
            }
        }
        compiled[i] = move(current);
    }

    for (int i = 0; i < queries; ++i) {
        string marker;
        string code;
        int macro_id = 0;
        *input >> marker >> code >> macro_id;
        int state = parse_state(code);
        cout << format_state(compiled[macro_id][state]) << '\n';
    }

    return 0;
}
