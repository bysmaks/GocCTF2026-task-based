#include <bits/stdc++.h>

using namespace std;

struct CentroidSolver {
    int n;
    vector<vector<pair<int, int>>> graph;
    vector<int> subtree;
    vector<int> centroid_parent;
    vector<char> removed;
    vector<char> active;
    vector<vector<pair<int, long long>>> paths;
    vector<multiset<long long>> bags;

    explicit CentroidSolver(int n_)
        : n(n_),
          graph(n + 1),
          subtree(n + 1),
          centroid_parent(n + 1, -1),
          removed(n + 1, 0),
          active(n + 1, 0),
          paths(n + 1),
          bags(n + 1) {}

    void add_edge(int u, int v, int w) {
        graph[u].push_back({v, w});
        graph[v].push_back({u, w});
    }

    void build() {
        decompose(1, -1);
    }

    void toggle(int node) {
        active[node] ^= 1;
        for (auto [centroid, dist] : paths[node]) {
            if (active[node]) {
                bags[centroid].insert(dist);
            } else {
                auto it = bags[centroid].find(dist);
                if (it != bags[centroid].end()) {
                    bags[centroid].erase(it);
                }
            }
        }
    }

    long long ask(int node) const {
        const long long INF = (1LL << 62);
        long long answer = INF;
        for (auto [centroid, dist] : paths[node]) {
            if (!bags[centroid].empty()) {
                answer = min(answer, dist + *bags[centroid].begin());
            }
        }
        return answer;
    }

private:
    void compute_subtree(int node, int parent) {
        subtree[node] = 1;
        for (auto [to, weight] : graph[node]) {
            (void)weight;
            if (to == parent || removed[to]) {
                continue;
            }
            compute_subtree(to, node);
            subtree[node] += subtree[to];
        }
    }

    int find_centroid(int node, int parent, int total) {
        for (auto [to, weight] : graph[node]) {
            (void)weight;
            if (to == parent || removed[to]) {
                continue;
            }
            if (subtree[to] > total / 2) {
                return find_centroid(to, node, total);
            }
        }
        return node;
    }

    void collect_paths(int node, int parent, int centroid, long long dist) {
        paths[node].push_back({centroid, dist});
        for (auto [to, weight] : graph[node]) {
            if (to == parent || removed[to]) {
                continue;
            }
            collect_paths(to, node, centroid, dist + weight);
        }
    }

    void decompose(int entry, int parent) {
        compute_subtree(entry, -1);
        int centroid = find_centroid(entry, -1, subtree[entry]);
        centroid_parent[centroid] = parent;
        removed[centroid] = 1;
        collect_paths(centroid, -1, centroid, 0);

        for (auto [to, weight] : graph[centroid]) {
            (void)weight;
            if (!removed[to]) {
                decompose(to, centroid);
            }
        }
    }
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

    int n = 0;
    int q = 0;
    int start = 0;
    *input >> n >> q >> start;

    CentroidSolver solver(n);
    for (int i = 0; i < n - 1; ++i) {
        int u = 0;
        int v = 0;
        int w = 0;
        *input >> u >> v >> w;
        solver.add_edge(u, v, w);
    }

    vector<pair<string, int>> queries;
    queries.reserve(q);
    for (int i = 0; i < q; ++i) {
        string op;
        int v = 0;
        *input >> op >> v;
        queries.push_back({op, v});
    }

    solver.build();
    solver.toggle(start);

    for (auto [op, v] : queries) {
        if (op == "TOGGLE") {
            solver.toggle(v);
        } else {
            cout << solver.ask(v) << '\n';
        }
    }

    return 0;
}
